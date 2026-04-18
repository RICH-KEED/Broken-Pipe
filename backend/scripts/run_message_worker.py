"""
Redis-backed chat job worker (BRPOP ``queue:messages`` → Groq → Neo4j persist).

**How to run** (from the ``backend`` directory — the folder that contains ``app/`` and
``scripts/``)::

    python -m scripts.run_message_worker

This is the supported entrypoint: it puts the backend root on ``sys.path`` so
``app.*`` imports resolve. Running ``python scripts/run_message_worker.py`` from the
same directory also works because this file prepends its parent directory to
``sys.path``.

Environment is loaded when ``app.settings`` is imported (``.env`` via
``pydantic-settings``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

try:
    from app.queue.message_queue import (
        MESSAGE_QUEUE_KEY,
        blocking_pop_message_job,
        get_redis,
    )
except ImportError:
    MESSAGE_QUEUE_KEY = "queue:messages"

    async def get_redis(settings):  # type: ignore[no-redef]
        from redis.asyncio import Redis

        url = (getattr(settings, "redis_url", None) or "").strip()
        if not url:
            return None
        return Redis.from_url(url, decode_responses=True)

    async def blocking_pop_message_job(redis_client, timeout_seconds: int):  # type: ignore[no-redef]
        out = await redis_client.brpop(MESSAGE_QUEUE_KEY, timeout=timeout_seconds)
        if out is None:
            return None
        _key, raw = out
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(
                f"queue: invalid JSON on {MESSAGE_QUEUE_KEY!r}, skipping: {raw!r}: {exc}",
                file=sys.stderr,
                flush=True,
            )
            return None
        if not isinstance(parsed, dict):
            print(
                f"queue: job is not a JSON object, skipping: {type(parsed).__name__}",
                file=sys.stderr,
                flush=True,
            )
            return None
        return parsed

from app.agents import build_builtin_registry
from app.agents.registry import AgentRegistry
from app.chat.groq_client import GroqAPIError, GroqChatClient
from app.chat.service import ChatService
from app.embeddings.ollama import OllamaEmbedder
from app.graph.neo4j import Neo4jConfig, Neo4jStore
from app.settings import settings

logger = logging.getLogger(__name__)


async def _process_job(
    *,
    chat_service: ChatService,
    job: dict,
) -> None:
    conversation_id = job.get("conversation_id")
    agent_id = job.get("agent_id")
    message = job.get("message")
    user_id = job.get("user_id")

    if not conversation_id or not agent_id or not (message or "").strip():
        print(f"job skip: missing conversation_id, agent_id, or message: {job!r}", flush=True)
        return

    user_message = str(message).strip()
    print(
        f"job start conversation_id={conversation_id!r} agent_id={agent_id!r}",
        flush=True,
    )

    client = GroqChatClient(api_key=settings.groq_api_key, model=settings.groq_model)
    messages = await chat_service.groq_messages_for_turn(
        conversation_id=str(conversation_id),
        user_id=user_id if user_id is None else str(user_id),
        agent_id=str(agent_id),
        user_message=user_message,
    )

    tokens: list[str] = []
    try:
        async for part in client.stream_chat(messages=messages):
            if part.__class__.__name__ == "ChatToken":
                tokens.append(part.text)
            else:
                await chat_service.persist_turn(
                    conversation_id=str(conversation_id),
                    agent_id=str(agent_id),
                    user_text=user_message,
                    assistant_text=part.text,
                )
                print(
                    f"job done conversation_id={conversation_id!r} agent_id={agent_id!r}",
                    flush=True,
                )
                return
    except GroqAPIError as e:
        logger.warning("Groq API error conversation_id=%r: %s", conversation_id, e.body[:4000])
        return

    final_text = "".join(tokens)
    if final_text:
        await chat_service.persist_turn(
            conversation_id=str(conversation_id),
            agent_id=str(agent_id),
            user_text=user_message,
            assistant_text=final_text,
        )
    print(
        f"job done conversation_id={conversation_id!r} agent_id={agent_id!r}",
        flush=True,
    )


async def main() -> None:
    neo4j_store = Neo4jStore(
        Neo4jConfig(
            uri=settings.neo4j_uri,
            user=settings.neo4j_user,
            password=settings.neo4j_password,
            vector_dim=settings.vector_dim,
        )
    )
    embedder = OllamaEmbedder(base_url=settings.ollama_url, model=settings.ollama_embed_model)
    agent_registry: AgentRegistry = build_builtin_registry()
    chat_service = ChatService(
        settings=settings,
        neo4j_store=neo4j_store,
        embedder=embedder,
        agent_registry=agent_registry,
    )

    try:
        await neo4j_store.connect()
        await neo4j_store.init_schema()
    except Exception as exc:
        print(f"neo4j connect/init_schema (best-effort): {exc}", flush=True)

    redis_client = await get_redis(settings)
    if redis_client is None:
        print("redis: redis_url is empty; set REDIS_URL in .env", file=sys.stderr, flush=True)
        await neo4j_store.close()
        raise SystemExit(1)

    print(f"worker listening on {MESSAGE_QUEUE_KEY!r}", flush=True)

    try:
        while True:
            job = await blocking_pop_message_job(redis_client, 0)
            if job is None:
                continue
            await _process_job(chat_service=chat_service, job=job)
    finally:
        await redis_client.aclose()
        await neo4j_store.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
