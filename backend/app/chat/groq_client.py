from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class ChatToken:
    text: str


@dataclass(frozen=True)
class ChatFinal:
    text: str
    usage: dict[str, Any] | None = None


class GroqAPIError(Exception):
    """Raised when Groq returns a non-success HTTP status (e.g. invalid or decommissioned model)."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Groq HTTP {status_code}: {body[:800]}")


class GroqChatClient:
    """
    Minimal OpenAI-compatible streaming client for Groq.
    Uses SSE-like streaming from /chat/completions with stream=true.
    """

    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.groq.com/openai/v1"):
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")

    async def stream_chat(
        self,
        *,
        messages: list[dict[str, Any]],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[ChatToken | ChatFinal]:
        if not self._api_key:
            raise RuntimeError("GROQ_API_KEY is not set")

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
            async with client.stream(
                "POST",
                f"{self._base_url}/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                if resp.status_code >= 400:
                    err_body = (await resp.aread()).decode(errors="replace")[:4000]
                    raise GroqAPIError(resp.status_code, err_body)
                resp.raise_for_status()
                final_text_parts: list[str] = []
                final_usage: dict[str, Any] | None = None

                async for raw_line in resp.aiter_lines():
                    if not raw_line:
                        continue
                    # OpenAI-compatible SSE format: "data: {...}" or "data: [DONE]"
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        break

                    chunk = json.loads(data)
                    # Typical shape: choices[0].delta.content
                    choices = chunk.get("choices") or []
                    if choices:
                        delta = choices[0].get("delta") or {}
                        content = delta.get("content")
                        if content:
                            final_text_parts.append(content)
                            yield ChatToken(text=content)

                    if chunk.get("usage") is not None:
                        final_usage = chunk["usage"]

                yield ChatFinal(text="".join(final_text_parts), usage=final_usage)

    async def complete_chat_json(
        self,
        *,
        messages: list[dict[str, Any]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        """Single non-streaming completion; response parsed as JSON (requires model json_mode support)."""
        if not self._api_key:
            raise RuntimeError("GROQ_API_KEY is not set")

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
            resp = await client.post(
                f"{self._base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code >= 400:
                raise GroqAPIError(resp.status_code, resp.text[:4000])
            data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise GroqAPIError(502, f"Unexpected Groq response shape: {data!s}") from e
        return json.loads(content)

