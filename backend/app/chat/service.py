from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from neo4j.exceptions import ServiceUnavailable

from app.agents.registry import AgentRegistry
from app.embeddings.ollama import OllamaEmbedder
from app.graph.neo4j import Neo4jStore
from app.memory.retrieval import retrieve_memory_context
from app.settings import Settings

# Messages shorter than this don't benefit from vector memory search.
_MIN_EMBED_LEN = 8


@dataclass
class ChatService:
    settings: Settings
    neo4j_store: Neo4jStore
    embedder: OllamaEmbedder
    agent_registry: AgentRegistry

    def build_system_message(self, agent_id: str, memory_context: str) -> str:
        base = self.agent_registry.system_prompt(agent_id)
        if not (memory_context or "").strip():
            return base
        return (
            base
            + "\n\n"
            + memory_context.strip()
            + "\n\nWhen the memory section above contains facts about the user, answer using them. "
            "Do not say you lack prior knowledge if those facts answer the question."
        )

    async def memory_context_for_chat(
        self,
        *,
        conversation_id: str,
        user_id: str | None,
        agent_id: str,
        query_text: str,
    ) -> str:
        try:
            await self.neo4j_store.connect()
            # Run both ensure calls in parallel — they are independent.
            await asyncio.gather(
                self.neo4j_store.ensure_conversation(
                    conversation_id=conversation_id, user_id=user_id
                ),
                self.neo4j_store.ensure_agent(agent_id=agent_id, name=agent_id),
            )
            # Skip expensive embedding + vector search for very short messages.
            if len(query_text.strip()) < _MIN_EMBED_LEN:
                return ""
            _memories, memory_context = await retrieve_memory_context(
                neo4j=self.neo4j_store,
                embedder=self.embedder,
                conversation_id=conversation_id,
                query_text=query_text,
                top_k=self.settings.memory_top_k,
            )
            return memory_context
        except ServiceUnavailable:
            return ""
        except (
            httpx.ConnectError,
            httpx.ConnectTimeout,
            httpx.TimeoutException,
            httpx.RemoteProtocolError,
            OSError,
        ):
            # Ollama (embeddings) not reachable — skip memory context,
            # chat still works fine without it.
            return ""

    async def groq_messages_for_turn(
        self,
        *,
        conversation_id: str,
        user_id: str | None,
        agent_id: str,
        user_message: str,
    ) -> list[dict[str, Any]]:
        # Fetch memory context and recent history in parallel.
        async def _fetch_history() -> list[dict]:
            try:
                await self.neo4j_store.connect()
                return await self.neo4j_store.list_recent_chat_messages(
                    conversation_id=conversation_id,
                    limit=self.settings.chat_history_max_messages,
                )
            except (ServiceUnavailable, asyncio.TimeoutError, OSError):
                return []

        async def _safe_memory_context() -> str:
            try:
                return await asyncio.wait_for(
                    self.memory_context_for_chat(
                        conversation_id=conversation_id,
                        user_id=user_id,
                        agent_id=agent_id,
                        query_text=user_message,
                    ),
                    timeout=4.0,  # Never stall chat for more than 4 s waiting for Ollama/Neo4j
                )
            except (asyncio.TimeoutError, Exception):
                return ""

        memory_context, hist = await asyncio.gather(
            _safe_memory_context(),
            _fetch_history(),
        )

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.build_system_message(agent_id, memory_context)},
        ]
        for row in hist:
            r = (row.get("role") or "").lower()
            if r not in ("user", "assistant"):
                continue
            t = (row.get("text") or "").strip()
            if not t:
                continue
            messages.append({"role": r, "content": t})
        messages.append({"role": "user", "content": user_message})
        return messages

    async def persist_turn(
        self,
        *,
        conversation_id: str,
        agent_id: str,
        user_text: str,
        assistant_text: str,
    ) -> None:
        try:
            await self.neo4j_store.connect()
            now = datetime.now(tz=timezone.utc).isoformat()
            user_mid = str(uuid.uuid4())
            asst_mid = str(uuid.uuid4())
            try:
                user_vec, asst_vec = await self.embedder.embed_batch([user_text, assistant_text])
            except Exception:
                user_vec, asst_vec = None, None

            await self.neo4j_store.add_message(
                message_id=user_mid,
                conversation_id=conversation_id,
                agent_id=None,
                role="user",
                text=user_text,
                ts_iso=now,
                embedding=user_vec,
            )
            await self.neo4j_store.add_message(
                message_id=asst_mid,
                conversation_id=conversation_id,
                agent_id=agent_id,
                role="assistant",
                text=assistant_text,
                ts_iso=now,
                embedding=asst_vec,
            )
        except ServiceUnavailable:
            pass
