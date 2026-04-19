import json
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from neo4j.exceptions import ServiceUnavailable
from pydantic import BaseModel, Field

from app.agents import build_builtin_registry
from app.agents.dynamic import DynamicNexusAgent
from app.agents.registry import AgentRegistry
from app.chat.groq_client import GroqAPIError, GroqChatClient
from app.chat.service import ChatService
from app.embeddings.ollama import OllamaEmbedder
from app.graph.neo4j import Neo4jConfig, Neo4jStore
from app.memory.llm_extract import extract_ingest_graph
from app.queue import get_redis, push_message_job
from app.settings import settings


app = FastAPI(title="NEXUS Backend", version="0.1.0")


neo4j_store = Neo4jStore(
    Neo4jConfig(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
        vector_dim=settings.vector_dim,
    )
)
embedder = OllamaEmbedder(base_url=settings.ollama_url, model=settings.ollama_embed_model)

agent_registry: AgentRegistry = build_builtin_registry()

chat_service = ChatService(
    settings=settings,
    neo4j_store=neo4j_store,
    embedder=embedder,
    agent_registry=agent_registry,
)


class AgentListItem(BaseModel):
    id: str
    display_name: str
    trigger_type: Literal["passive", "proactive"]
    domain: str
    graph_scope: list[str]
    mood_model: bool


class RegisterAgentRequest(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=32)
    display_name: str = Field(..., min_length=1, max_length=64)
    system_prompt: str = Field(..., min_length=1, max_length=12000)
    trigger_type: Literal["passive", "proactive"] = "passive"
    domain: str = Field(default="custom", max_length=64)
    graph_scope: list[str] = Field(default_factory=list)
    mood_model: bool = False


class ChatRequest(BaseModel):
    conversation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = "BIANCA"
    message: str
    metadata: dict[str, Any] | None = None
    user_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    agent_id: str
    text: str


class HistoryLine(BaseModel):
    role: str
    text: str


class HistoryResponse(BaseModel):
    conversation_id: str
    messages: list[HistoryLine]


class ChatQueuedResponse(BaseModel):
    ok: bool = True
    job_id: str
    conversation_id: str
    agent_id: str


@app.on_event("startup")
async def _startup() -> None:
    try:
        await neo4j_store.connect()
        await neo4j_store.init_schema()
    except Exception:
        # Allow API to boot even if Neo4j isn't running yet.
        pass

    from app.proactive.scheduler import setup_scheduler
    _sched = setup_scheduler()
    _sched.start()

    # Initialise Firebase Admin SDK for FCM push notifications (optional).
    import os
    from app.fcm import sender as fcm
    creds = settings.firebase_credentials_path
    if creds and os.path.exists(creds):
        fcm.initialize(creds)
    else:
        import logging
        logging.getLogger(__name__).info(
            "[FCM] firebase_credentials_path not set or file not found — "
            "running without push notifications (polling still works)."
        )


@app.on_event("shutdown")
async def _shutdown() -> None:
    from app.proactive.scheduler import scheduler
    if scheduler.running:
        scheduler.shutdown(wait=False)
    await neo4j_store.close()


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/v1/history/{conversation_id}", response_model=HistoryResponse)
async def get_history(conversation_id: str, limit: int = 80):
    """Return recent chat turns from Neo4j (oldest → newest). Requires Neo4j up."""
    lim = max(1, min(limit, 200))
    try:
        await neo4j_store.connect()
        rows = await neo4j_store.list_recent_chat_messages(
            conversation_id=conversation_id,
            limit=lim,
        )
        lines: list[HistoryLine] = []
        for r in rows:
            role = (r.get("role") or "").strip().lower()
            t = (r.get("text") or "").strip()
            if role not in ("user", "assistant") or not t:
                continue
            lines.append(HistoryLine(role=role, text=t))
        return HistoryResponse(conversation_id=conversation_id, messages=lines)
    except ServiceUnavailable:
        raise HTTPException(
            status_code=503,
            detail="Neo4j is not available — chat history lives in the graph. Run: docker compose up -d",
        ) from None


@app.get("/v1/agents", response_model=list[AgentListItem])
def list_agents():
    return [
        AgentListItem(
            id=a.id,
            display_name=a.display_name,
            trigger_type=a.trigger_type,
            domain=a.domain,
            graph_scope=a.graph_scope,
            mood_model=a.mood_model,
        )
        for a in agent_registry.list_public()
    ]


@app.post("/v1/agents/register")
def register_agent(body: RegisterAgentRequest):
    if not settings.allow_dynamic_agent_registration:
        raise HTTPException(status_code=403, detail="dynamic agent registration is disabled")
    try:
        key = AgentRegistry.validate_new_id(body.agent_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    if agent_registry.has(key):
        raise HTTPException(status_code=409, detail="agent_id already registered")
    agent_registry.register(
        DynamicNexusAgent(
            agent_id=key,
            display_name=body.display_name.strip(),
            prompt=body.system_prompt.strip(),
            trigger_type=body.trigger_type,
            domain=(body.domain or "").strip() or "custom",
            graph_scope=body.graph_scope,
            mood_model=body.mood_model,
        )
    )
    return {"ok": True, "agent_id": key}


@app.post("/v1/chat/queue", response_model=ChatQueuedResponse)
async def chat_queue(req: ChatRequest):
    """
    Enqueue a user turn for the background worker (`python -m scripts.run_message_worker`).
    The assistant reply is written to Neo4j when the worker runs; there is no HTTP response body with the reply.
    """
    redis_client = await get_redis(settings)
    if redis_client is None:
        raise HTTPException(
            status_code=503,
            detail="Redis is not configured. Set REDIS_URL in .env and start Redis (e.g. docker compose up -d).",
        )
    job_id = str(uuid.uuid4())
    job: dict[str, Any] = {
        "job_id": job_id,
        "conversation_id": req.conversation_id,
        "agent_id": req.agent_id,
        "message": req.message,
        "user_id": req.user_id,
    }
    try:
        await push_message_job(redis_client, job)
    finally:
        await redis_client.aclose()
    return ChatQueuedResponse(
        job_id=job_id,
        conversation_id=req.conversation_id,
        agent_id=req.agent_id,
    )


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    client = GroqChatClient(api_key=settings.groq_api_key, model=settings.groq_model)
    messages = await chat_service.groq_messages_for_turn(
        conversation_id=req.conversation_id,
        user_id=req.user_id,
        agent_id=req.agent_id,
        user_message=req.message,
    )
    tokens: list[str] = []
    try:
        async for part in client.stream_chat(messages=messages):
            if part.__class__.__name__ == "ChatToken":
                tokens.append(part.text)
            else:
                await chat_service.persist_turn(
                    conversation_id=req.conversation_id,
                    agent_id=req.agent_id,
                    user_text=req.message,
                    assistant_text=part.text,
                )
                return ChatResponse(conversation_id=req.conversation_id, agent_id=req.agent_id, text=part.text)
    except GroqAPIError as e:
        raise HTTPException(status_code=502, detail=e.body[:4000]) from None

    final_text = "".join(tokens)
    if final_text:
        await chat_service.persist_turn(
            conversation_id=req.conversation_id,
            agent_id=req.agent_id,
            user_text=req.message,
            assistant_text=final_text,
        )
    return ChatResponse(conversation_id=req.conversation_id, agent_id=req.agent_id, text=final_text)


@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    client = GroqChatClient(api_key=settings.groq_api_key, model=settings.groq_model)
    try:
        while True:
            payload = await ws.receive_json()
            conversation_id = payload.get("conversation_id") or str(uuid.uuid4())
            agent_id = payload.get("agent_id") or "BIANCA"
            message = payload.get("message") or ""
            user_id = payload.get("user_id")
            if not message:
                await ws.send_json({"type": "error", "message": "message is required"})
                continue

            messages = await chat_service.groq_messages_for_turn(
                conversation_id=conversation_id,
                user_id=user_id,
                agent_id=agent_id,
                user_message=message,
            )

            message_id = str(uuid.uuid4())
            await ws.send_json({"type": "start", "conversation_id": conversation_id, "message_id": message_id})

            final_text = ""
            usage: dict[str, Any] | None = None
            try:
                async for part in client.stream_chat(messages=messages):
                    if part.__class__.__name__ == "ChatToken":
                        await ws.send_json({"type": "token", "text": part.text})
                    else:
                        final_text = part.text
                        usage = getattr(part, "usage", None)
            except GroqAPIError as e:
                await ws.send_json({"type": "error", "message": e.body[:4000]})
                continue

            await chat_service.persist_turn(
                conversation_id=conversation_id,
                agent_id=agent_id,
                user_text=message,
                assistant_text=final_text,
            )

            await ws.send_json(
                {
                    "type": "final",
                    "conversation_id": conversation_id,
                    "message_id": message_id,
                    "text": final_text,
                    "usage": usage,
                }
            )
    except WebSocketDisconnect:
        return


class IngestRequest(BaseModel):
    conversation_id: str | None = None
    text: str
    source: str = "manual"
    # If true (default), call Groq once to normalize the fact + extract entities/relations before Neo4j write.
    extract_relations: bool = True


@app.get("/v1/proactive/pending/{user_id}")
async def get_pending_proactive(user_id: str):
    """Return all unseen proactive messages for this user."""
    from app.proactive.store import get_pending_messages
    messages = await get_pending_messages(user_id)
    return {
        "messages": [
            {
                "id": m.id,
                "agent_id": m.agent_id,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ]
    }


@app.post("/v1/proactive/{msg_id}/seen")
async def mark_proactive_seen(msg_id: str):
    """Mark a proactive message as seen."""
    from app.proactive.store import mark_seen
    await mark_seen(msg_id)
    return {"ok": True}


class DeviceRegisterRequest(BaseModel):
    user_id: str = "flutter-mobile"
    token: str


@app.post("/v1/devices/register")
def register_device(body: DeviceRegisterRequest):
    """Register (or refresh) an FCM device token for push notifications."""
    from app.fcm.device_store import register_token
    register_token(body.user_id, body.token)
    return {"ok": True}


@app.post("/v1/proactive/trigger/{agent_id}")
async def trigger_proactive_now(agent_id: str, user_id: str = "flutter-mobile"):
    """Manually trigger a proactive message (for testing)."""
    from app.proactive.engine import generate_proactive_message
    msg = await generate_proactive_message(agent_id, user_id)
    return {"id": msg.id, "content": msg.content}


@app.post("/v1/ingest")
async def ingest(req: IngestRequest):
    text_norm = (req.text or "").strip()
    if not text_norm:
        raise HTTPException(status_code=400, detail="text is required")

    memory_to_store = text_norm
    extracted: dict[str, Any] | None = None
    entities: list[dict[str, str]] = []
    relations: list[dict[str, str]] = []

    use_llm = settings.ingest_llm_extract and req.extract_relations
    if use_llm and settings.groq_api_key:
        try:
            gx = GroqChatClient(api_key=settings.groq_api_key, model=settings.groq_model)
            ext = await extract_ingest_graph(client=gx, raw_note=text_norm)
            memory_to_store = (ext.memory or "").strip() or text_norm
            entities = ext.entities
            relations = ext.relations
            extracted = {
                "memory": memory_to_store,
                "entities": entities,
                "relations": relations,
            }
        except (GroqAPIError, ValueError, KeyError, RuntimeError, json.JSONDecodeError) as e:
            extracted = {"error": str(e)[:500], "fallback": True}
            memory_to_store = text_norm
            entities = []
            relations = []

    try:
        await neo4j_store.connect()
        # Same stored memory line in this conversation → skip new chunk (after LLM normalize).
        if req.conversation_id:
            existing = await neo4j_store.find_memory_chunk_id_for_conversation_text(
                conversation_id=req.conversation_id,
                text=memory_to_store,
            )
            if existing:
                out: dict[str, Any] = {
                    "ok": True,
                    "chunk_id": existing,
                    "deduplicated": True,
                    "stored_text": memory_to_store,
                }
                if extracted is not None:
                    out["extracted"] = extracted
                return out

        vec = await embedder.embed(memory_to_store)
        chunk_id = str(uuid.uuid4())
        now = datetime.now(tz=timezone.utc).isoformat()
        await neo4j_store.add_memory_chunk(
            chunk_id=chunk_id,
            conversation_id=req.conversation_id,
            text=memory_to_store,
            source=req.source,
            ts_iso=now,
            embedding=vec,
        )
        if entities:
            try:
                await neo4j_store.merge_ingest_extraction(
                    chunk_id=chunk_id,
                    entities=entities,
                    relations=relations,
                )
            except Exception:
                # MemoryChunk is already stored; graph extras are best-effort.
                pass
    except ServiceUnavailable:
        raise HTTPException(
            status_code=503,
            detail=(
                "Neo4j is not reachable on NEO4J_URI (connection refused). "
                "Start it: from the backend folder run `docker compose up -d`."
            ),
        ) from None
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.TimeoutException) as e:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Ollama is not reachable at {settings.ollama_url} (embeddings). "
                "Start the Ollama app on this machine, or set OLLAMA_URL in .env. "
                f"Underlying error: {e!s}"
            ),
        ) from None

    out: dict[str, Any] = {
        "ok": True,
        "chunk_id": chunk_id,
        "deduplicated": False,
        "stored_text": memory_to_store,
    }
    if extracted is not None:
        out["extracted"] = extracted
    return out

