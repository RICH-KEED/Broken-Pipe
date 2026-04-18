from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.embeddings.ollama import OllamaEmbedder
from app.graph.neo4j import Neo4jStore


@dataclass(frozen=True)
class RetrievedMemory:
    id: str
    text: str
    source: str
    ts: str
    score: float


async def retrieve_memory_context(
    *,
    neo4j: Neo4jStore,
    embedder: OllamaEmbedder,
    conversation_id: str | None,
    query_text: str,
    top_k: int,
) -> tuple[list[RetrievedMemory], str]:
    # Best-effort schema (vector index can fail on dimension mismatch, etc.).
    # Never bail out here: conversation-scoped memory fallback must still run.
    try:
        await neo4j.ensure_schema()
    except Exception:
        pass

    rows: list[dict] = []
    try:
        query_vec = await embedder.embed(query_text)
        rows = await neo4j.vector_search_memory(
            embedding=query_vec, top_k=top_k, conversation_id=conversation_id
        )
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.TimeoutException):
        pass
    except Exception:
        pass

    # If vector path failed or returned nothing, load recent MemoryChunks for this thread.
    if not rows and conversation_id:
        try:
            raw = await neo4j.list_memory_chunks_for_conversation(
                conversation_id=conversation_id, limit=top_k
            )
            rows = [{**r, "score": 0.0} for r in raw]
        except Exception:
            rows = []

    memories = [
        RetrievedMemory(
            id=r.get("id", ""),
            text=r.get("text", ""),
            source=r.get("source", ""),
            ts=r.get("ts", ""),
            score=float(r.get("score") or 0.0),
        )
        for r in rows
    ]

    if not memories:
        return memories, ""

    # Keep it compact and model-friendly.
    lines: list[str] = ["Relevant memory (verbatim snippets):"]
    for m in memories:
        snippet = (m.text or "").strip()
        if len(snippet) > 600:
            snippet = snippet[:600].rstrip() + "…"
        lines.append(f"- [{m.source} @ {m.ts} | {m.id} | score={m.score:.3f}] {snippet}")
    return memories, "\n".join(lines)

