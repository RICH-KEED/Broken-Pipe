from __future__ import annotations

from app.agents.base import NexusAgent


class DefaultAgent(NexusAgent):
    """Used when `agent_id` is missing from the registry."""

    @property
    def id(self) -> str:
        return "DEFAULT"

    @property
    def display_name(self) -> str:
        return "Nexus"

    @property
    def domain(self) -> str:
        return "general"

    def system_prompt(self) -> str:
        return (
            "You are a helpful companion in the NEXUS app. "
            "Be clear, kind, and conversational. "
            "Do not claim to be a specific named agent unless the user chose one."
        )
