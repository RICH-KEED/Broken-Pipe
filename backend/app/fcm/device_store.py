"""
In-memory FCM device token registry.

Tokens are keyed by user_id.  On server restart the tokens are lost — the
Flutter client re-registers its token on every launch, so this is fine for
the single-user / dev use-case.  For production, persist to Neo4j or Redis.
"""
from __future__ import annotations

from collections import defaultdict

_tokens: dict[str, set[str]] = defaultdict(set)


def register_token(user_id: str, token: str) -> None:
    _tokens[user_id].add(token)


def unregister_token(user_id: str, token: str) -> None:
    _tokens[user_id].discard(token)


def get_tokens(user_id: str) -> list[str]:
    return list(_tokens.get(user_id, set()))


def all_tokens() -> dict[str, list[str]]:
    return {uid: list(toks) for uid, toks in _tokens.items()}
