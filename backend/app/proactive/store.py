from __future__ import annotations

from datetime import datetime, timezone

from app.graph.neo4j import Neo4jConfig, Neo4jStore
from app.proactive.models import ProactiveMessage
from app.settings import settings

_store = Neo4jStore(
    Neo4jConfig(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
        vector_dim=settings.vector_dim,
    )
)


async def _get_driver():
    await _store.connect()
    return _store.driver


async def save_proactive_message(msg: ProactiveMessage) -> None:
    driver = await _get_driver()
    q = """
    CREATE (p:ProactiveMessage {
        id: $id,
        agent_id: $agent_id,
        user_id: $user_id,
        content: $content,
        seen: false,
        created_at: datetime($created_at)
    })
    """
    async with driver.session(database="neo4j") as session:
        await session.run(
            q,
            id=msg.id,
            agent_id=msg.agent_id,
            user_id=msg.user_id,
            content=msg.content,
            created_at=msg.created_at.replace(tzinfo=timezone.utc).isoformat()
            if msg.created_at.tzinfo is None
            else msg.created_at.isoformat(),
        )


async def get_pending_messages(user_id: str) -> list[ProactiveMessage]:
    driver = await _get_driver()
    q = """
    MATCH (p:ProactiveMessage {user_id: $user_id, seen: false})
    RETURN p.id AS id, p.agent_id AS agent_id, p.user_id AS user_id,
           p.content AS content, p.seen AS seen, toString(p.created_at) AS created_at
    ORDER BY p.created_at DESC
    """
    async with driver.session(database="neo4j") as session:
        res = await session.run(q, user_id=user_id)
        rows = await res.data()

    messages: list[ProactiveMessage] = []
    for row in rows:
        raw_ts = row.get("created_at") or ""
        try:
            ts = datetime.fromisoformat(raw_ts)
        except (ValueError, TypeError):
            ts = datetime.utcnow()
        messages.append(
            ProactiveMessage(
                id=row["id"],
                agent_id=row["agent_id"],
                user_id=row["user_id"],
                content=row["content"],
                seen=bool(row.get("seen", False)),
                created_at=ts,
            )
        )
    return messages


async def mark_seen(msg_id: str) -> None:
    driver = await _get_driver()
    q = """
    MATCH (p:ProactiveMessage {id: $id})
    SET p.seen = true
    """
    async with driver.session(database="neo4j") as session:
        await session.run(q, id=msg_id)
