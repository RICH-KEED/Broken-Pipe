from __future__ import annotations

import httpx

from app.agents.registry import build_builtin_registry
from app.proactive.models import ProactiveMessage
from app.proactive.store import save_proactive_message
from app.settings import settings

_registry = build_builtin_registry()

_BIANCA_PROMPT = (
    "Based on what you know about this person and your previous conversations, "
    "send them a short, warm, personal check-in message. "
    "Make it feel like you're thinking of them. Keep it to 1-2 sentences max. "
    "Do NOT start with 'Hey' or 'Hi'. Be creative and personal."
)

_ERIC_PROMPT = (
    "Generate a short, interesting daily learning tip or insight. "
    "It should be a concrete fact or actionable idea. 2-3 sentences max."
)


async def generate_proactive_message(
    agent_id: str, user_id: str = "flutter-mobile"
) -> ProactiveMessage:
    """
    Ask the agent to generate a proactive check-in message.
    Uses the agent's system prompt and calls Groq directly with a fast model.
    """
    system_prompt = _registry.system_prompt(agent_id)
    initiation_prompt = _BIANCA_PROMPT if agent_id.upper() == "BIANCA" else _ERIC_PROMPT

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": initiation_prompt},
    ]

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json={
                "model": "llama-3.1-8b-instant",
                "messages": messages,
                "max_tokens": 150,
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()

    msg = ProactiveMessage(
        agent_id=agent_id.upper(),
        user_id=user_id,
        content=content,
    )
    await save_proactive_message(msg)

    # Fire a real push notification if FCM is configured.
    # Falls back gracefully to polling if not initialised.
    from app.fcm import sender as fcm
    if fcm.is_ready():
        await fcm.send_to_user(
            user_id=user_id,
            title=agent_id.upper(),
            body=content,
            data={"agent_id": agent_id.lower(), "message_id": msg.id},
        )

    return msg
