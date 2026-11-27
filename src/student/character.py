"""Immutable character identity backed by the public canonical record."""
from src.api import CharacterDefinition


class Character:
    """Character(agent_id); expose a read-only str agent_id property."""

    def __init__(self, agent_id: str) -> None:
        # The public record validates the ID and hands back a safe copy.
        checked = CharacterDefinition(agent_id)
        self._agent_id = checked.agent_id

    @property
    def agent_id(self) -> str:
        return self._agent_id
