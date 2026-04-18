from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from neo4j import AsyncDriver, AsyncGraphDatabase
from neo4j.exceptions import ClientError

from app.memory.llm_extract import _slug_key


@dataclass(frozen=True)
class Neo4jConfig:
    uri: str
    user: str
    password: str
    vector_dim: int


class Neo4jStore:
    def __init__(self, cfg: Neo4jConfig):
        self._cfg = cfg
        self._driver: AsyncDriver | None = None
        self._schema_initialized: bool = False

    async def connect(self) -> None:
        if self._driver is not None:
            return
        self._driver = AsyncGraphDatabase.driver(
            self._cfg.uri,
            auth=(self._cfg.user, self._cfg.password),
        )
        self._schema_initialized = False

    async def close(self) -> None:
        if self._driver is None:
            return
        await self._driver.close()
        self._driver = None
        self._schema_initialized = False

    @property
    def driver(self) -> AsyncDriver:
        if self._driver is None:
            raise RuntimeError("Neo4j driver not connected")
        return self._driver

    async def init_schema(self) -> None:
        schema_path = Path(__file__).with_name("schema.cypher")
        cypher = schema_path.read_text(encoding="utf-8")
        statements = [s.strip() for s in cypher.split(";") if s.strip()]

        async with self.driver.session(database="neo4j") as session:
            for stmt in statements:
                # VECTOR INDEX statements use $vector_dim
                await session.run(stmt, vector_dim=self._cfg.vector_dim)
        self._schema_initialized = True

    async def ensure_schema(self) -> None:
        """
        Best-effort schema initializer.
        Useful when Neo4j is started after the API process.
        """
        if self._schema_initialized:
            return
        await self.connect()
        await self.init_schema()

    async def ensure_agent(self, *, agent_id: str, name: str | None = None) -> None:
        q = """
        MERGE (a:Agent {id: $id})
        ON CREATE SET a.name = coalesce($name, $id)
        """
        async with self.driver.session(database="neo4j") as session:
            await session.run(q, id=agent_id, name=name)

    async def ensure_conversation(self, *, conversation_id: str, user_id: str | None = None) -> None:
        q = """
        MERGE (c:Conversation {id: $cid})
        WITH c
        FOREACH (_ IN CASE WHEN $uid IS NULL THEN [] ELSE [1] END |
          MERGE (u:User {id: $uid})
          MERGE (u)-[:HAS_CONVERSATION]->(c)
        )
        """
        async with self.driver.session(database="neo4j") as session:
            await session.run(q, cid=conversation_id, uid=user_id)

    async def add_message(
        self,
        *,
        message_id: str,
        conversation_id: str,
        agent_id: str | None,
        role: str,
        text: str,
        ts_iso: str,
        embedding: list[float] | None,
    ) -> None:
        q = """
        MERGE (c:Conversation {id: $cid})
        CREATE (m:Message {
          id: $mid,
          role: $role,
          text: $text,
          ts: datetime($ts),
          embedding: $embedding
        })
        MERGE (c)-[:HAS_MESSAGE]->(m)
        WITH m
        FOREACH (_ IN CASE WHEN $aid IS NULL THEN [] ELSE [1] END |
          MERGE (a:Agent {id: $aid})
          MERGE (a)-[:SENT]->(m)
        )
        """
        async with self.driver.session(database="neo4j") as session:
            await session.run(
                q,
                mid=message_id,
                cid=conversation_id,
                aid=agent_id,
                role=role,
                text=text,
                ts=ts_iso,
                embedding=embedding,
            )

    async def list_recent_chat_messages(
        self, *, conversation_id: str, limit: int
    ) -> list[dict[str, Any]]:
        """Return up to `limit` most recent messages, ordered oldest → newest for the API."""
        q = """
        MATCH (c:Conversation {id: $cid})-[:HAS_MESSAGE]->(m:Message)
        WITH m ORDER BY m.ts DESC, CASE WHEN m.role = 'assistant' THEN 1 ELSE 0 END DESC, m.id DESC
        LIMIT $limit
        WITH m ORDER BY m.ts ASC, CASE WHEN m.role = 'user' THEN 0 ELSE 1 END ASC, m.id ASC
        RETURN m.role AS role, m.text AS text
        """
        async with self.driver.session(database="neo4j") as session:
            res = await session.run(q, cid=conversation_id, limit=limit)
            return await res.data()

    async def find_memory_chunk_id_for_conversation_text(
        self, *, conversation_id: str, text: str
    ) -> str | None:
        """Exact text match for this conversation (after strip)."""
        q = """
        MATCH (c:Conversation {id: $cid})-[:HAS_MEMORY]->(mc:MemoryChunk)
        WHERE mc.text = $text
        RETURN mc.id AS id
        LIMIT 1
        """
        async with self.driver.session(database="neo4j") as session:
            res = await session.run(q, cid=conversation_id, text=text)
            row = await res.single()
        if row is None:
            return None
        return row.get("id")

    async def add_memory_chunk(
        self,
        *,
        chunk_id: str,
        conversation_id: str | None,
        text: str,
        source: str,
        ts_iso: str,
        embedding: list[float],
    ) -> None:
        q = """
        CREATE (mc:MemoryChunk {
          id: $id,
          text: $text,
          source: $source,
          ts: datetime($ts),
          embedding: $embedding
        })
        WITH mc
        FOREACH (_ IN CASE WHEN $cid IS NULL THEN [] ELSE [1] END |
          MERGE (c:Conversation {id: $cid})
          MERGE (c)-[:HAS_MEMORY]->(mc)
        )
        """
        async with self.driver.session(database="neo4j") as session:
            await session.run(
                q,
                id=chunk_id,
                cid=conversation_id,
                text=text,
                source=source,
                ts=ts_iso,
                embedding=embedding,
            )

    async def merge_ingest_extraction(
        self,
        *,
        chunk_id: str,
        entities: list[dict[str, str]],
        relations: list[dict[str, str]],
    ) -> None:
        """Link MemoryChunk to GraphEntity nodes and merge typed edges (LLM extract)."""
        if not entities:
            return
        ent_rows: list[dict[str, str]] = []
        for e in entities:
            name = (e.get("name") or "").strip()
            if not name:
                continue
            ent_rows.append(
                {
                    "key": _slug_key(name),
                    "name": name,
                    "kind": (e.get("kind") or "other")[:64],
                }
            )
        if not ent_rows:
            return

        rel_rows: list[dict[str, str]] = []
        for r in relations:
            fr = (r.get("from") or "").strip()
            to = (r.get("to") or "").strip()
            pred = (r.get("type") or r.get("predicate") or "RELATED_TO").strip()[:64]
            if not fr or not to:
                continue
            rel_rows.append(
                {
                    "from_key": _slug_key(fr),
                    "to_key": _slug_key(to),
                    "predicate": pred,
                }
            )

        q_entities = """
        MATCH (mc:MemoryChunk {id: $chunk_id})
        UNWIND $entities AS ent
        MERGE (e:GraphEntity {key: ent.key})
        ON CREATE SET e.name = ent.name, e.kind = ent.kind
        MERGE (mc)-[:MENTIONS]->(e)
        """
        async with self.driver.session(database="neo4j") as session:
            await session.run(q_entities, chunk_id=chunk_id, entities=ent_rows)
            if rel_rows:
                q_rels = """
                UNWIND $relations AS rel
                MATCH (a:GraphEntity {key: rel.from_key})
                MATCH (b:GraphEntity {key: rel.to_key})
                MERGE (a)-[r:NEXUS_REL {predicate: rel.predicate}]->(b)
                """
                await session.run(q_rels, relations=rel_rows)

    async def list_memory_chunks_for_conversation(
        self, *, conversation_id: str, limit: int
    ) -> list[dict[str, Any]]:
        q = """
        MATCH (c:Conversation {id: $cid})-[:HAS_MEMORY]->(mc:MemoryChunk)
        RETURN mc.id AS id, mc.text AS text, mc.source AS source, toString(mc.ts) AS ts
        ORDER BY mc.ts DESC
        LIMIT $limit
        """
        async with self.driver.session(database="neo4j") as session:
            res = await session.run(q, cid=conversation_id, limit=limit)
            return await res.data()

    async def vector_search_memory(
        self,
        *,
        embedding: list[float],
        top_k: int,
        conversation_id: str | None = None,
    ) -> list[dict[str, Any]]:
        # Use Neo4j vector index procedure (5.11+): db.index.vector.queryNodes
        # When scoping to a conversation, fetch many global candidates, then join to that
        # conversation with MATCH (clearer than EXISTS; avoids variable scoping surprises).
        index_k = top_k if conversation_id is None else max(top_k * 40, 80)
        if conversation_id is None:
            q = """
            CALL db.index.vector.queryNodes('memory_embedding', $limit_k, $embedding)
            YIELD node AS mc, score
            RETURN mc.id AS id, mc.text AS text, mc.source AS source, toString(mc.ts) AS ts, score
            ORDER BY score DESC
            LIMIT $limit_k
            """
            params: dict[str, Any] = {"limit_k": top_k, "embedding": embedding}
        else:
            q = """
            CALL db.index.vector.queryNodes('memory_embedding', $index_k, $embedding)
            YIELD node AS mc, score
            MATCH (c:Conversation {id: $cid})-[:HAS_MEMORY]->(mc)
            RETURN mc.id AS id, mc.text AS text, mc.source AS source, toString(mc.ts) AS ts, score
            ORDER BY score DESC
            LIMIT $limit_k
            """
            params = {
                "index_k": index_k,
                "limit_k": top_k,
                "embedding": embedding,
                "cid": conversation_id,
            }
        try:
            async with self.driver.session(database="neo4j") as session:
                res = await session.run(q, **params)
                rows = await res.data()
            return rows
        except ClientError as e:
            # If schema/index isn't initialized yet, return empty and let caller proceed.
            msg = str(e)
            if "There is no such vector schema index" in msg:
                return []
            raise

