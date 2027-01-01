from datetime import datetime, timezone

BURG_ID = 123726717067067393  # Burg discord profile ID

# Discord server IDs
YR_DISCORD_ID = 252268956033875970  # Yuri's Revenge - Server ID
CNCNET_DISCORD_ID = 188156159620939776
BLITZ_DISCORD_ID = 818265922615377971
DEV_DISCORD_ID = 1089195585984286860

# discords where this bot resides
DISCORDS = {
    YR_DISCORD_ID:
        {
            "qm_bot_channel_id": 1039026321826787338,
            "ladders": ["ra2", "yr", "blitz", "blitz-2v2", "ra2-2v2"]
        },
    CNCNET_DISCORD_ID:
        {
            "qm_bot_channel_id": 1039608594057924609,
            "ladders": ["d2k", "ra", "ra-2v2", "ra2", "ra2-2v2", "yr", "blitz", "blitz-2v2"]
        },
    DEV_DISCORD_ID:
        {
            "qm_bot_channel_id": 1373149510372560987,
            "ladders": ["ra2", "yr", "blitz", "blitz-2v2", "ra2-2v2"]
        }
}

QM_BOT_CHANNEL_NAME = "ladder-bot"

# UI interaction settings
BUTTON_COOLDOWN_SECONDS = 10  # Per-button, per-user cooldown for interactive commands

# Optional links shown as sub-bullets under a ladder's line in the active matches bot message.
# ladder -> list of (text, expires_utc); each link is hidden once its expires_utc is reached.
# Wrap urls in <> to suppress Discord's auto link preview embed.
LADDER_EVENT_LINKS = {
    "ra2-2v2": [
        (
            "🎄❄️ [Holiday Event Leaderboard](<https://ladder.cncnet.org/events/ra2-2v2-holiday-2026>) ☃️🎅",
            datetime(2027, 2, 1, tzinfo=timezone.utc),
        ),
        (
            "🗳️ **PLEASE VOTE:** [RA2 2v2 Map Poll](<https://ladder.cncnet.org/map-polls/1>)",
            datetime(2027, 1, 15, tzinfo=timezone.utc),  # last shown on January 14
        ),
    ],
}

CNCNET_LADDER_DEV_DISCORD_BOT_LOGS_ID = 1240364999931854999  # cncnet ladder development discord, #bot-logs channel ID
