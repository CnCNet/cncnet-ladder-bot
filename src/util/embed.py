from typing import Optional

import discord

player_color_to_emoji = {
    "red": "🔴",
    "blue": "🔵",
    "light blue": ":light_blue:",
    "green": "🟢",
    "yellow": "🟡",
    "purple": "🟣",
    "black": "⚫",
    "white": "⚪",
    "orange": "🟠",
    "brown": "🟤",
    "pink": "🌸",  # No good circle emoji for pink, optional alternative
    # Add more mappings if needed
}

game_color = {
    "ra2": discord.Color.red(),
    "ra2-2v2": discord.Color.dark_red(),
    "ra": discord.Color.green(),
    "blitz": discord.Color.orange(),
    "yr": discord.Color.purple(),
    # "black": "⚫",
    # "white": "⚪",
    "blitz-2v2": discord.Color.teal(),
    # "brown": "🟤",
    # "pink": "🌸",  # No good circle emoji for pink, optional alternative
    # Add more mappings if needed
}


def _create_base_embed(ladder_abbrev: str, match_data: dict) -> discord.Embed:
    """Create the base embed with title, description, and thumbnail."""
    embed = discord.Embed(
        title=ladder_abbrev.upper(),
        description=f"{match_data['mapName']}\n{match_data['gameDuration']}",
        color=game_color.get(ladder_abbrev.lower(), discord.Color.light_gray())
    )
    embed.set_thumbnail(url=match_data["mapUrl"])
    return embed


def _youtube_url(youtube_profile: str) -> str:
    """Build a YouTube URL from a profile value (handle, @handle, channel ID, or full URL)."""
    profile = youtube_profile.strip()
    if profile.startswith(("http://", "https://")):
        return profile
    if profile.startswith("UC") and len(profile) == 24:
        return f"https://www.youtube.com/channel/{profile}"
    return f"https://www.youtube.com/@{profile.lstrip('@')}"


def _youtube_display_name(youtube_profile: str) -> str:
    """
    Short link text for a YouTube profile. Discord won't render a masked link whose
    text is itself a URL, so strip a full URL down to its handle (e.g. "KirovReporting").
    """
    profile = youtube_profile.strip().rstrip('/')
    if profile.startswith(("http://", "https://")):
        segments = [s for s in profile.split('?')[0].split('/') if s]
        handle = next((s for s in segments if s.startswith('@')), None)
        if handle:
            return handle.lstrip('@')
        return "YouTube"
    return profile.lstrip('@')


def _get_stream_link(player: dict, is_observer: bool) -> Optional[str]:
    """
    Return a markdown stream link for the player, or None.

    Twitch takes priority; YouTube is used as a fallback when the player isn't on Twitch.
    Observers show their link whenever a profile exists (no live check).
    """
    twitch_profile = player.get('twitchProfile')
    twitch_live = player.get('twitchLiveAtStart', False)
    youtube_profile = player.get('youtubeProfile')
    youtube_live = player.get('liveAtStart', False)

    if twitch_profile and (is_observer or twitch_live):
        return f"[{twitch_profile}](https://www.twitch.tv/{twitch_profile})"
    if youtube_profile and (is_observer or youtube_live):
        return f"[{_youtube_display_name(youtube_profile)}]({_youtube_url(youtube_profile)})"
    return None


def _format_player_string(player: dict, is_observer: bool) -> str:
    """Format a player's display string with color emoji, faction, and Twitch/YouTube link."""
    player_name = player['playerName']
    stream_link = _get_stream_link(player, is_observer)
    watch_suffix = f" - Watch at: {stream_link}" if stream_link else ""

    # Observers don't show color emoji or faction
    if is_observer:
        return f"{player_name}{watch_suffix}"

    player_color = get_player_color_from_index(player['playerColor']).lower()
    color_emoji = player_color_to_emoji.get(player_color, "")
    faction = player['playerFaction']
    return f"{color_emoji} {player_name} ({faction}){watch_suffix}"


def create_embeds(ladder_abbrev: str, match_data: list) -> list:
    embeds = []

    for match in match_data:
        if match['ladderType'] == "1vs1":
            embed = create_1v1_match_embed(ladder_abbrev=ladder_abbrev, match_data=match)
        elif match['ladderType'] == "2vs2":
            embed = create_team_match_embed(ladder_abbrev=ladder_abbrev, match_data=match)
        else:
            raise ValueError(f"Unexpected ladderType: {match['ladderType']}")  # More specific exception
        embeds.append(embed)

        if len(embeds) >= 10:
            break

    return embeds


def get_player_color_from_index(color_index: int):
    if color_index == 0:
        return "yellow"
    elif color_index == 1:
        return "red"
    elif color_index == 2:
        return "blue"
    elif color_index == 3:
        return "green"
    elif color_index == 4:
        return "orange"
    elif color_index == 5:
        return "light blue"
    elif color_index == 6:
        return "purple"
    elif color_index == 7:
        return "pink"
    raise ValueError(f"Unexpected color index: {str(color_index)}")


def create_team_match_embed(ladder_abbrev: str, match_data: dict) -> discord.Embed:
    embed = _create_base_embed(ladder_abbrev, match_data)

    # Group players by team
    teams = {}
    for player in match_data['players']:
        team_id = player['teamId']
        if team_id not in teams:
            teams[team_id] = []
        teams[team_id].append(player)

    # Add a field for each team
    for team_id, players in teams.items():
        is_observer = not team_id or str(team_id) == "observer"

        player_list = []
        for player in players:
            player_string = _format_player_string(player, is_observer)
            player_list.append(player_string)

        team_name = "Observer" if is_observer else f"Team {team_id}"

        embed.add_field(
            name=team_name,
            value="\n".join(player_list),
            inline=False
        )

    return embed


def create_1v1_match_embed(ladder_abbrev: str, match_data: dict) -> discord.Embed:
    embed = _create_base_embed(ladder_abbrev, match_data)

    # Separate observers from regular players
    observers = []
    players = []

    for player in match_data['players']:
        player_team = player.get('playerTeam')
        player_faction = player.get('playerFaction')

        # Detect observer by team field or faction
        if player_team == 'observer' or player_faction == 'Observer':
            observers.append(player)
        else:
            players.append(player)

    # Add regular players (numbered sequentially, excluding observers)
    for index, player in enumerate(players, start=1):
        player_string = _format_player_string(player, is_observer=False)

        embed.add_field(
            name=f"Player {index}",
            value=player_string,
            inline=False
        )

    # Add observers section
    if observers:
        observer_list = []
        for player in observers:
            player_string = _format_player_string(player, is_observer=True)
            observer_list.append(player_string)

        embed.add_field(
            name="Observer",
            value="\n".join(observer_list),
            inline=False
        )

    return embed
