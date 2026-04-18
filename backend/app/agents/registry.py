from __future__ import annotations

import re
from dataclasses import dataclass

from app.agents.base import NexusAgent, TriggerType
from app.agents.bianca import BiancaAgent
from app.agents.eric import EricAgent
from app.agents.fallback import DefaultAgent


@dataclass(frozen=True)
class AgentPublic:
    id: str
    display_name: str
    trigger_type: TriggerType
    domain: str
    graph_scope: list[str]
    mood_model: bool


_AGENT_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")


class AgentRegistry:
    def __init__(self, *, default: NexusAgent | None = None) -> None:
        self._default = default or DefaultAgent()
        self._agents: dict[str, NexusAgent] = {}

    def register(self, agent: NexusAgent) -> None:
        key = agent.id.strip().upper()
        self._agents[key] = agent

    def get(self, agent_id: str) -> NexusAgent:
        if not (agent_id or "").strip():
            return self._default
        key = agent_id.strip().upper()
        return self._agents.get(key, self._default)

    def has(self, agent_id: str) -> bool:
        key = (agent_id or "").strip().upper()
        return key in self._agents

    def list_public(self) -> list[AgentPublic]:
        out: list[AgentPublic] = []
        for a in sorted(self._agents.values(), key=lambda x: x.id):
            out.append(
                AgentPublic(
                    id=a.id.upper(),
                    display_name=a.display_name,
                    trigger_type=a.trigger_type,
                    domain=a.domain,
                    graph_scope=list(a.graph_scope),
                    mood_model=a.mood_model,
                )
            )
        return out

    def system_prompt(self, agent_id: str) -> str:
        return self.get(agent_id).system_prompt()

    @staticmethod
    def validate_new_id(agent_id: str) -> str:
        s = agent_id.strip().upper()
        if not _AGENT_ID_RE.match(s):
            raise ValueError(
                "agent_id must start with a letter and be at most 32 chars "
                "(letters, digits, underscore only)"
            )
        if s == "DEFAULT":
            raise ValueError("reserved agent_id")
        return s


def build_builtin_registry() -> AgentRegistry:
    reg = AgentRegistry()
    reg.register(BiancaAgent())
    reg.register(EricAgent())
    return reg
