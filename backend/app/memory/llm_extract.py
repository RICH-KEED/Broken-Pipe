from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.chat.groq_client import GroqAPIError, GroqChatClient


@dataclass(frozen=True)
class IngestExtraction:
    """Structured output used before embedding + MemoryChunk write."""

    memory: str
    entities: list[dict[str, str]]
    relations: list[dict[str, str]]


def _slug_key(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9_.-]+", "", s)
    return (s[:200] or "entity")[:200]


def _coerce_extraction(raw: dict[str, Any], fallback_text: str) -> IngestExtraction:
    memory = (raw.get("memory") or "").strip() or fallback_text
    entities_out: list[dict[str, str]] = []
    for e in raw.get("entities") or []:
        if not isinstance(e, dict):
            continue
        name = str(e.get("name") or "").strip()
        if not name:
            continue
        kind = str(e.get("kind") or "other").strip()[:64]
        entities_out.append({"name": name, "kind": kind})

    relations_out: list[dict[str, str]] = []
    for r in raw.get("relations") or []:
        if not isinstance(r, dict):
            continue
        fr = str(r.get("from") or "").strip()
        to = str(r.get("to") or "").strip()
        pred = str(r.get("type") or r.get("predicate") or "RELATED_TO").strip()[:64]
        if not fr or not to:
            continue
        relations_out.append({"from": fr, "to": to, "type": pred})

    return IngestExtraction(memory=memory, entities=entities_out, relations=relations_out)


EXTRACTION_SYSTEM = """You help build a small knowledge graph from a short user note.
Return ONLY valid JSON with this shape:
{
  "memory": "one concise English sentence capturing the fact to remember",
  "entities": [{"name":"string","kind":"person|preference|thing|topic|other"}],
  "relations": [{"from":"entity name","type":"UPPER_SNAKE_RELATION","to":"entity name"}]
}
Rules:
- "memory" must be self-contained and factual.
- "entities" should include the main things named or implied (e.g. the user as "User" if unnamed).
- "relations" must only reference names that appear in "entities" (or "User").
- Omit "entities"/"relations" if empty arrays.
- No markdown, no extra keys."""


async def extract_ingest_graph(
    *, client: GroqChatClient, raw_note: str
) -> IngestExtraction:
    data = await client.complete_chat_json(
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM},
            {"role": "user", "content": raw_note},
        ],
        temperature=0.15,
        max_tokens=800,
    )
    if not isinstance(data, dict):
        raise ValueError("LLM JSON root must be an object")
    return _coerce_extraction(data, fallback_text=raw_note.strip())


__all__ = ["IngestExtraction", "extract_ingest_graph", "_slug_key"]
