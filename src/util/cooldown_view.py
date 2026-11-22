"""Base discord.ui.View with per-button, per-user cooldowns and active-button highlighting."""
import time

import discord
from discord.ui import View, Button

from src.constants.constants import BUTTON_COOLDOWN_SECONDS


class CooldownView(View):

    def __init__(self, cooldown_seconds: int = BUTTON_COOLDOWN_SECONDS, timeout: float = 300):
        super().__init__(timeout=timeout)
        self.cooldown_seconds = cooldown_seconds
        self.last_interaction_time = {}  # (user_id, button_id) -> timestamp

    def is_on_cooldown(self, user_id: int, button_id: str) -> tuple[bool, float]:
        """Return (on_cooldown, remaining_seconds) for this user and button."""
        key = (user_id, button_id)
        if key not in self.last_interaction_time:
            return False, 0.0

        remaining = self.cooldown_seconds - (time.time() - self.last_interaction_time[key])
        if remaining > 0:
            return True, remaining
        return False, 0.0

    async def reject_if_on_cooldown(self, interaction: discord.Interaction, button_id: str, label: str) -> bool:
        """
        If the user is on cooldown for this button, tell them (ephemeral) and return True.
        Otherwise record the click and return False.
        """
        on_cooldown, remaining = self.is_on_cooldown(interaction.user.id, button_id)
        if on_cooldown:
            await interaction.response.send_message(
                f"Please wait {remaining:.0f} seconds before clicking {label} again.",
                ephemeral=True
            )
            return True

        self.last_interaction_time[(interaction.user.id, button_id)] = time.time()
        return False

    def highlight(self, active_id: str) -> None:
        """Style the active button primary (blue) and the rest secondary (gray)."""
        for child in self.children:
            if isinstance(child, Button):
                child.style = discord.ButtonStyle.primary if child.custom_id == active_id else discord.ButtonStyle.secondary
