from __future__ import annotations

from app.agents.base import NexusAgent, TriggerType


class DynamicNexusAgent(NexusAgent):
    """Runtime-registered agent (dev / plugins) with a static system prompt."""

    def __init__(
        self,
        *,
        agent_id: str,
        display_name: str,
        prompt: str,
        trigger_type: TriggerType = "passive",
        domain: str = "custom",
        graph_scope: list[str] | None = None,
        mood_model: bool = False,
    ) -> None:
        self._id = agent_id.upper()
        self._display_name = display_name
        self._prompt = prompt
        self._trigger_type: TriggerType = trigger_type
        self._domain = domain
        self._graph_scope = list(graph_scope or [])
        self._mood_model = mood_model

    @property
    def id(self) -> str:
        return self._id

    @property
    def display_name(self) -> str:
        return self._display_name

    @property
    def trigger_type(self) -> TriggerType:
        return self._trigger_type

    @property
    def domain(self) -> str:
        return self._domain

    @property
    def graph_scope(self) -> list[str]:
        return self._graph_scope

    @property
    def mood_model(self) -> bool:
        return self._mood_model

    def system_prompt(self) -> str:
        return self._prompt
