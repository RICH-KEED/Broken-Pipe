"""
FCM device token registry — persisted to a local JSON file so tokens
survive backend restarts. The Flutter app re-registers on every launch
anyway, but this prevents the window where a restart loses all tokens.
"""
from __future__ import annotations

import json
import logging
import os
from collections import defaultdict

logger = logging.getLogger(__name__)

_STORE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "fcm_tokens.json"
)
_tokens: dict[str, set[str]] = defaultdict(set)
_loaded = False


def _load() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    try:
        path = os.path.abspath(_STORE_PATH)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for uid, toks in data.items():
                _tokens[uid] = set(toks)
            logger.info("[FCM] Loaded %d token(s) from disk.", sum(len(v) for v in _tokens.values()))
    except Exception as exc:
        logger.warning("[FCM] Could not load token store: %s", exc)


def _save() -> None:
    try:
        path = os.path.abspath(_STORE_PATH)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({uid: list(toks) for uid, toks in _tokens.items()}, f)
    except Exception as exc:
        logger.warning("[FCM] Could not save token store: %s", exc)


def register_token(user_id: str, token: str) -> None:
    _load()
    _tokens[user_id].add(token)
    _save()
    logger.info("[FCM] Token registered for user_id=%s", user_id)


def unregister_token(user_id: str, token: str) -> None:
    _load()
    _tokens[user_id].discard(token)
    _save()


def get_tokens(user_id: str) -> list[str]:
    _load()
    return list(_tokens.get(user_id, set()))


def all_tokens() -> dict[str, list[str]]:
    _load()
    return {uid: list(toks) for uid, toks in _tokens.items()}
