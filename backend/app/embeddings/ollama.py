from __future__ import annotations

from collections.abc import Sequence

import httpx


class OllamaEmbedder:
    def __init__(self, *, base_url: str, model: str, timeout_s: float = 20.0):
        self._base_url = base_url.rstrip("/")
        self._model = model
        # Keep connect timeout short so a missing Ollama doesn't stall chat.
        self._timeout = httpx.Timeout(timeout_s, connect=2.0)

    async def embed(self, text: str) -> list[float]:
        vectors = await self.embed_batch([text])
        return vectors[0]

    async def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []

        payload = {"model": self._model, "input": list(texts)}

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(f"{self._base_url}/api/embed", json=payload)
            resp.raise_for_status()
            data = resp.json()

        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list):
            raise RuntimeError(f"Unexpected Ollama response shape: {data!r}")

        # /api/embed returns {"embeddings": [[...], [...]], "model": "...", ...}
        return embeddings

