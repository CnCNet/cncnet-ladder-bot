import asyncio
from datetime import datetime, timezone
from typing import Optional

import discord

from src.util.cooldown_view import CooldownView
from src.util.logger import MyLogger
from src.util.time_window import parse_window, describe_window

logger = MyLogger("Candle")

# button custom_id -> rolling window hours (None = calendar month)
PERIOD_HOURS = {"24h": 24, "48h": 48, "monthly": None}
PERIOD_LABELS = {"24h": "Last 24h", "48h": "Last 48h", "monthly": "Monthly"}
MAX_CANDLE_HEIGHT = 15


def _build_candle_body(wins: int, losses: int, points: int) -> str:
    total_games = wins + losses

    if total_games > MAX_CANDLE_HEIGHT:
        # Scale down proportionally
        scale_factor = MAX_CANDLE_HEIGHT / total_games
        red_blocks = round(losses * scale_factor)
        green_blocks = round(wins * scale_factor)

        # Ensure at least 1 block if there are wins/losses
        if losses > 0 and red_blocks == 0:
            red_blocks = 1
        if wins > 0 and green_blocks == 0:
            green_blocks = 1

        # Adjust if total exceeds max (due to rounding)
        if red_blocks + green_blocks > MAX_CANDLE_HEIGHT:
            if red_blocks > green_blocks:
                red_blocks -= 1
            else:
                green_blocks -= 1
    else:
        red_blocks = losses
        green_blocks = wins

    # Flame on top, losses (red) above wins (green)
    message = "🔥\n" + "🟥\n" * red_blocks + "🟩\n" * green_blocks

    win_rate = wins / total_games * 100
    points_display = f"+{points}" if points >= 0 else str(points)
    message += f"\n📊 **{wins}W - {losses}L** ({win_rate:.1f}% WR) | {points_display} points"
    return message


def build_candle_message(player: str, ladder: str, wins: int, losses: int, points: int,
                         period: str = "24h", window: Optional[dict] = None):
    """
    Build the candle visualization message.

    Args:
        player: Player name
        ladder: Ladder name
        wins: Number of wins
        losses: Number of losses
        points: Points gained/lost
        period: "24h", "48h" or "monthly"
        window: Rolling window from parse_window() (for 24h/48h). If None for a rolling
                period, falls back to the legacy "today (UTC day)" header.

    Returns:
        Formatted candle message string
    """
    now_utc = datetime.now(timezone.utc)

    if period == "monthly":
        start_of_month = now_utc.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_name = now_utc.strftime('%B %Y')
        message = f"**{player}** on **{ladder.upper()}** - This Month's Candle ({month_name})\n"
        message += f"*Month started <t:{int(start_of_month.timestamp())}:R>*\n\n"
        no_games_msg = "this month"
    elif window:
        hours = window["hours"]
        message = f"**{player}** on **{ladder.upper()}** - Last {hours}h Candle\n"
        message += f"{describe_window(window)}\n\n"
        no_games_msg = f"in the last {hours}h"
    else:
        # Legacy API response (calendar UTC day, no window info)
        start_of_day = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
        message = f"**{player}** on **{ladder.upper()}** - Today's Candle ({now_utc.strftime('%Y-%m-%d')} UTC)\n"
        message += f"*Day started <t:{int(start_of_day.timestamp())}:R>*\n\n"
        no_games_msg = "today"

    if wins + losses == 0:
        message += f"🕯️ No games played {no_games_msg}"
    else:
        message += _build_candle_body(wins, losses, points)

    return message


async def _load_candle(cnc_api_client, player: str, ladder: str, period: str) -> tuple[Optional[str], Optional[str]]:
    """Fetch stats and build the candle. Returns (message, None) on success or (None, user_error_message)."""
    hours = PERIOD_HOURS[period]
    if hours is None:
        stats = await asyncio.to_thread(cnc_api_client.fetch_player_monthly_stats, ladder, player)
    else:
        stats = await asyncio.to_thread(cnc_api_client.fetch_player_daily_stats, ladder, player, hours)

    label = PERIOD_LABELS[period]
    if isinstance(stats, Exception):
        logger.error(f"Exception fetching {label} stats for {player} on {ladder}: {type(stats).__name__}, {str(stats)}")
        return None, f"Error: Could not fetch {label} stats for {player} on {ladder.upper()}"

    if "error" in stats:
        logger.error(f"API error fetching {label} stats for {player} on {ladder}: {stats.get('error')}")
        return None, f"Error: Could not fetch {label} stats for {player} on {ladder.upper()}"

    window = parse_window(stats) if hours is not None else None
    if hours is not None and hours != 24 and window is None:
        # Older API ignores ?hours and returns the calendar day; don't mislabel it
        return None, f"{label} stats aren't available yet."

    message = build_candle_message(
        player, ladder,
        stats.get('wins', 0), stats.get('losses', 0), stats.get('points', 0),
        period, window
    )
    return message, None


class CandleView(CooldownView):
    """Interactive view with Last 24h / Last 48h / Monthly buttons for the candle command."""

    def __init__(self, player: str, ladder: str, cnc_api_client, initial_period: str = "24h", **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.ladder = ladder
        self.cnc_api_client = cnc_api_client
        self.current_period = initial_period
        self.highlight(initial_period)

    async def _show_period(self, interaction: discord.Interaction, period: str):
        if await self.reject_if_on_cooldown(interaction, period, PERIOD_LABELS[period]):
            return

        await interaction.response.defer()

        message, error = await _load_candle(self.cnc_api_client, self.player, self.ladder, period)
        if error:
            await interaction.followup.send(error, ephemeral=True)
            return

        self.current_period = period
        self.highlight(period)
        await interaction.edit_original_response(content=message, view=self)

    @discord.ui.button(label="Last 24h", style=discord.ButtonStyle.primary, custom_id="24h")
    async def last_24h_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._show_period(interaction, "24h")

    @discord.ui.button(label="Last 48h", style=discord.ButtonStyle.secondary, custom_id="48h")
    async def last_48h_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._show_period(interaction, "48h")

    @discord.ui.button(label="Monthly", style=discord.ButtonStyle.secondary, custom_id="monthly")
    async def monthly_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._show_period(interaction, "monthly")


async def candle(ctx, bot, player, ladder, ladders, cnc_api_client):
    """Show a player's win/loss candle for the last 24h, with 48h and monthly toggles."""
    if not player:
        await ctx.send("Usage: `!candle <player> <ladder>`")
        return

    # Case-insensitive ladder matching
    ladder_map = {l.lower(): l for l in ladders}
    ladder_actual = ladder_map.get(ladder.lower())
    if not ladder_actual:
        await ctx.send(f"Invalid ladder '{ladder}'. Available ladders: {', '.join(ladders)}")
        return

    message, error = await _load_candle(cnc_api_client, player, ladder_actual, "24h")
    if error:
        await ctx.send(error)
        return

    view = CandleView(player, ladder_actual, cnc_api_client, initial_period="24h")
    await ctx.send(message, view=view)
