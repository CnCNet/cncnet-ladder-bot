"""
Demonstration of the /today command output (ladder-wide top gainers/losers, last 24h / 48h).

Uses the real formatter from src/commands/daily_top.py with sample API responses.
Run: python -m src.adhoc.demo_daily_top_output
"""
from src.commands.daily_top import build_daily_top_content

EMOJI_REPLACEMENTS = {
    "🥇": "[1st]", "🥈": "[2nd]", "🥉": "[3rd]",
    "📈": "[UP]", "📉": "[DOWN]", "–": "-", "•": "*", "→": "->",
}


def console_safe(text: str) -> str:
    for emoji, replacement in EMOJI_REPLACEMENTS.items():
        text = text.replace(emoji, replacement)
    return text.encode("ascii", "replace").decode("ascii")


def print_content(scenario: str, ladder: str, data: dict):
    content = build_daily_top_content(ladder, data, data.get("hours", 24))
    print("=" * 70)
    print(f"SCENARIO: {scenario}")
    print("=" * 70)
    print(console_safe(content["title"]))
    print(console_safe(content["description"]))
    for name, value in content["fields"]:
        print()
        print(console_safe(name))
        print(console_safe(value))
    print()
    print(console_safe(content["footer"]))
    print()


def entry(player, wins, losses, points_won, points_lost):
    return {
        "player": player, "wins": wins, "losses": losses,
        "points_won": points_won, "points_lost": points_lost,
        "points": points_won - points_lost, "games": wins + losses,
    }


if __name__ == "__main__":
    print_content("Busy day (full lists)", "ra2", {
        "ladder": "ra2", "date": "2026-11-21", "hours": 24,
        "from": "2026-11-20T12:00:00+00:00", "to": "2026-11-21T12:00:00+00:00",
        "best": [
            entry("alice", 7, 1, 124, 12),
            entry("ProPlayer", 6, 2, 110, 30),
            entry("tank_rush", 5, 1, 80, 14),
            entry("Kirov", 4, 2, 70, 25),
            entry("Seal", 3, 0, 40, 0),
        ],
        "worst": [
            entry("bob", 0, 6, 0, 87),
            entry("newbie*42", 1, 5, 12, 70),
            entry("Yuri", 2, 5, 25, 66),
            entry("Tanya", 1, 3, 10, 45),
            entry("GI", 0, 2, 0, 20),
        ],
    })

    print_content("Quiet day, 48h button (short lists)", "blitz-2v2", {
        "ladder": "blitz-2v2", "date": "2026-11-21", "hours": 48,
        "from": "2026-11-19T12:00:00+00:00", "to": "2026-11-21T12:00:00+00:00",
        "best": [entry("solo_queue", 1, 0, 15, 0)],
        "worst": [],
    })

    print_content("No games yet, 48h on the 1st (window clamped to month start)", "yr", {
        "ladder": "yr", "date": "2026-12-01", "hours": 48,
        "from": "2026-12-01T00:00:00+00:00", "to": "2026-12-01T09:30:00+00:00",
        "best": [], "worst": [],
    })
