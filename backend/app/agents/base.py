from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal

TriggerType = Literal["passive", "proactive"]


class NexusAgent(ABC):
    """
    One agent = one persona + metadata for routing, graph scope, and future proactive/tone hooks.
    Subclasses are the only place that define long system prompts.
    """

    @property
    @abstractmethod
    def id(self) -> str:
        """Stable key, e.g. BIANCA (uppercase recommended)."""

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human label for clients."""

    @property
    def trigger_type(self) -> TriggerType:
        return "passive"

    @property
    def domain(self) -> str:
        return "general"

    @property
    def graph_scope(self) -> list[str]:
        """Neo4j labels or logical scopes this agent may read/write (future enforcement)."""
        return []

    @property
    def mood_model(self) -> bool:
        """Whether dynamic mood selection applies (BIANCA=True once tone engine exists)."""
        return False

    @abstractmethod
    def system_prompt(self) -> str:
        """Base system instruction before memory/history injection."""
