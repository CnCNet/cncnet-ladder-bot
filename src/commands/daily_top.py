import asyncio
from typing import Optional

import discord
import requests

from src.util.cooldown_view import CooldownView
from src.util.logger import MyLogger
from src.util.time_window import parse_window, fallback_window, describe_window
from src.util.utils import is_error, get_exception_msg, send_message_to_log_channel

logger = MyLogger("DailyTop")

DEFAULT_HOURS = 24
PERIOD_HOURS = {"24h": 24, "48h": 48}  # button custom_id -> hours

MEDALS = ["🥇", "🥈", "🥉"]
_MARKDOWN_CHARS = "\\*_~`|>"


def _escape_markdown(text: str) -> str:
    """Escape Discord markdown characters so player names render literally."""
    return "".join(f"\\{c}" if c in _MARKDOWN_CHARS else c for c in str(text))


def _format_entries(entries: list, empty_msg: str, use_medals: bool = True) -> str:
    if not entries:
        return f"*{empty_msg}*"

    lines = []
    for i, entry in enumerate(entries):
        rank = MEDALS[i] if use_medals and i < len(MEDALS) else f"{i + 1}."
        name = _escape_markdown(entry.get("player", "?"))
        points = int(entry.get("points", 0))
        wins = int(entry.get("wins", 0))
        losses = int(entry.get("losses", 0))
        lines.append(f"{rank} **{name}** {points:+d} ({wins}W-{losses}L)")
    return "\n".join(lines)


def build_daily_top_content(ladder: str, data: dict, hours: int = DEFAULT_HOURS) -> dict:
    """
    Build the display content for the /today command from the API response.

    Pure function (no Discord objects) so it can be exercised from demo scripts.

    Returns:
        dict with title, description, fields (list of (name, value)), footer
    """
    window = parse_window(data) or fallback_window(hours)
    hours = window["hours"]

    return {
        "title": f"{ladder.upper()} – Biggest Movers (Last {hours}h)",
        "description": describe_window(window),
        "fields": [
            ("📈 Top Gainers", _format_entries(data.get("best") or [], f"No one has gained points in the last {hours}h")),
            ("📉 Top Losers", _format_entries(data.get("worst") or [], f"No one has lost points in the last {hours}h", use_medals=False)),
        ],
        "footer": "Ranked by net points • Updates every 5 minutes",
    }


def build_daily_top_embed(ladder: str, data: dict, hours: int = DEFAULT_HOURS) -> discord.Embed:
    content = build_daily_top_content(ladder, data, hours)
    embed = discord.Embed(
        title=content["title"],
        description=content["description"],
        color=discord.Color.gold(),
    )
    for name, value in content["fields"]:
        embed.add_field(name=name, value=value, inline=True)
    embed.set_footer(text=content["footer"])
    return embed


def _is_not_found(result) -> bool:
    return (
        isinstance(result, requests.HTTPError)
        and result.response is not None
        and result.response.status_code == 404
    )


async def _load_daily_top(bot, cnc_api_client, ladder: str, hours: int) -> tuple[Optional[discord.Embed], Optional[str]]:
    """Fetch and build the embed. Returns (embed, None) on success or (None, user_error_message)."""
    # requests is synchronous; run it off the event loop
    result = await asyncio.to_thread(cnc_api_client.fetch_ladder_daily_top, ladder, hours)

    if _is_not_found(result):
        return None, (
            f"Top movers aren't available for **{ladder.upper()}** "
            f"(clan ladder, no active season, or not yet supported)."
        )

    if is_error(result):
        logger.error(f"Exception fetching daily top for {ladder} ({hours}h): {type(result).__name__}, {result}")
        await send_message_to_log_channel(bot=bot, msg=get_exception_msg(e=result))
        return None, f"Error: Could not fetch top movers for {ladder.upper()}"

    if not isinstance(result, dict) or "best" not in result or "worst" not in result:
        logger.error(f"Unexpected daily top response for {ladder} ({hours}h): {result}")
        return None, f"Error: Unexpected response fetching top movers for {ladder.upper()}"

    return build_daily_top_embed(ladder, result, hours), None


class DailyTopView(CooldownView):
    """Interactive view with 24h/48h buttons for the /today command."""

    def __init__(self, bot, ladder: str, cnc_api_client, initial_period: str = "24h"):
        super().__init__()
        self.bot = bot
        self.ladder = ladder
        self.cnc_api_client = cnc_api_client
        self.current_period = initial_period
        self.highlight(initial_period)

    async def _show_period(self, interaction: discord.Interaction, period: str, label: str):
        if await self.reject_if_on_cooldown(interaction, period, label):
            return

        await interaction.response.defer()

        embed, error = await _load_daily_top(self.bot, self.cnc_api_client, self.ladder, PERIOD_HOURS[period])
        if error:
            await interaction.followup.send(error, ephemeral=True)
            return

        self.current_period = period
        self.highlight(period)
        await interaction.edit_original_response(embed=embed, view=self)

    @discord.ui.button(label="Last 24h", style=discord.ButtonStyle.primary, custom_id="24h")
    async def last_24h_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._show_period(interaction, "24h", "Last 24h")

    @discord.ui.button(label="Last 48h", style=discord.ButtonStyle.secondary, custom_id="48h")
    async def last_48h_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._show_period(interaction, "48h", "Last 48h")


async def daily_top(ctx, bot, ladder, ladders, cnc_api_client):
    """Show the top 5 net point gainers and losers on a ladder over the last 24h, with a 48h toggle."""
    if not ladders:
        await ctx.send("Error: No ladders available")
        return

    ladder_map = {l.lower(): l for l in ladders}
    ladder_actual = ladder_map.get((ladder or "").lower())
    if not ladder_actual:
        await ctx.send(f"Invalid ladder '{ladder}'. Available ladders: {', '.join(ladders)}")
        return

    embed, error = await _load_daily_top(bot, cnc_api_client, ladder_actual, DEFAULT_HOURS)
    if error:
        await ctx.send(error)
        return

    await ctx.send(embed=embed, view=DailyTopView(bot, ladder_actual, cnc_api_client, initial_period="24h"))
