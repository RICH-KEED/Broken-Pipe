from __future__ import annotations

import json
import sys
from typing import Any, Protocol

from redis.asyncio import Redis

MESSAGE_QUEUE_KEY = "queue:messages"


class _HasRedisUrl(Protocol):
    redis_url: str


async def get_redis(settings: _HasRedisUrl) -> Redis | None:
    url = (settings.redis_url or "").strip()
    if not url:
        return None
    return Redis.from_url(url, decode_responses=True)


async def push_message_job(redis_client: Redis, job: dict[str, Any]) -> None:
    payload = json.dumps(job, separators=(",", ":"), ensure_ascii=False)
    await redis_client.lpush(MESSAGE_QUEUE_KEY, payload)


async def blocking_pop_message_job(
    redis_client: Redis, timeout_seconds: int
) -> dict[str, Any] | None:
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
