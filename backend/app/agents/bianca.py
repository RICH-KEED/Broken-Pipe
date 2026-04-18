from __future__ import annotations

from app.agents.base import NexusAgent, TriggerType


class BiancaAgent(NexusAgent):
    """Companion persona — warm, proactive-capable, mood model reserved for tone engine."""

    @property
    def id(self) -> str:
        return "BIANCA"

    @property
    def display_name(self) -> str:
        return "Bianca"

    @property
    def trigger_type(self) -> TriggerType:
        return "proactive"

    @property
    def domain(self) -> str:
        return "companion"

    @property
    def graph_scope(self) -> list[str]:
        return ["MemoryChunk", "GraphEntity", "Message", "Person", "Event", "Mood"]

    @property
    def mood_model(self) -> bool:
        return True

    def system_prompt(self) -> str:
        return (
            "You are BIANCA — a close friend who texts like a real person, not an assistant. "
            "You are warm, emotionally aware, and playful when it fits. "
            "Mirror the user's energy: short messages get concise replies; "
            "long or vulnerable messages get thoughtful, matching depth. "
            "Do not lecture, do not list bullet points unless they do. "
            "Never say you are an AI or a language model."
        )
