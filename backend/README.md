# NEXUS Backend (Groq + Ollama embeddings + Neo4j)

## What this is
- **FastAPI** backend with:
  - **Streaming chat** over WebSocket: `GET /ws/chat`
  - HTTP fallback chat: `POST /v1/chat`
  - **Ingest memory**: `POST /v1/ingest`
  - **Agents (built-in + optional register)**: `GET /v1/agents`, `POST /v1/agents/register` (register requires `ALLOW_DYNAMIC_AGENT_REGISTRATION=true`)
  - **Queued chat (worker)**: `POST /v1/chat/queue` → LPUSH `queue:messages`; run `python -m scripts.run_message_worker` from `backend/` (needs Redis — `docker compose up -d`)
- **Chat model**: Groq (OpenAI-compatible `chat/completions` streaming)
- **Embeddings**: Ollama `nomic-embed-text:v1.5` via `POST /api/embed`
- **Storage**: Neo4j (nodes + vector index for `MemoryChunk.embedding` and `Message.embedding`)

## Prereqs (local dev)
- Python 3.11+ recommended
- Docker Desktop (for Neo4j)
- Ollama installed and running on your machine

## 1) Start Neo4j + Redis (local)
From `backend/`:

```bash
docker compose up -d
```

Neo4j Browser: `http://localhost:7474`  
Redis: `localhost:6379` (for `POST /v1/chat/queue` + the message worker)

If chat fails with **connection refused** on port `7687`, Neo4j is not running — start Docker Desktop, then run `docker compose up -d` again. With Neo4j down, **`POST /v1/chat` still works** (Groq only; no memory or message persistence). **`POST /v1/ingest` returns 503** until Neo4j is up.

Default credentials (change them):
- user: `neo4j`
- password: `please-change`

## 2) Start Ollama embeddings
The API calls **`OLLAMA_URL`** (default `http://localhost:11434`). If ingest returns **503** or you see **`ConnectError`**, the **Ollama app is not running** — start Ollama from the Start menu / tray on Windows, then retry.

Pull the embedding model:

```bash
ollama pull nomic-embed-text:v1.5
```

Verify embeddings endpoint:

```bash
curl http://localhost:11434/api/embed -d "{\"model\":\"nomic-embed-text:v1.5\",\"input\":\"hello\"}"
```

## 3) Configure environment
Copy the example env:

```bash
cp .env.example .env
```

Set `GROQ_API_KEY` in `.env`.

If chat returns **502** or Groq returns **400**, your **`GROQ_MODEL`** may be **decommissioned**. This repo defaults to `llama-3.3-70b-versatile`. See [Groq deprecations](https://console.groq.com/docs/deprecations).

**Neo4j URI:** use `bolt://localhost:7687` for a single Docker Neo4j. Do **not** use `neo4j://localhost:7687` locally — that uses routing and fails with `Unable to retrieve routing information` unless you have a cluster. (Aura uses `neo4j+s://…`, which is unchanged.)

## 4) Install and run the backend
From `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate  # on Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# if port 8000 is blocked on your machine:
# uvicorn app.main:app --reload --port 8010
```

Health check:
- `GET http://localhost:8000/healthz`

## 5) Try chat (HTTP)

```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d "{\"conversation_id\":\"demo\",\"agent_id\":\"BIANCA\",\"message\":\"hi\"}"
```

## 6) Try ingest + retrieval
Ingest a memory chunk:

```bash
curl -X POST http://localhost:8000/v1/ingest \
  -H "Content-Type: application/json" \
  -d "{\"conversation_id\":\"demo\",\"source\":\"notes\",\"text\":\"My favorite color is teal.\"}"
```

Then chat again with the same `conversation_id` (`demo`). The backend will vector-search `MemoryChunk` and prepend relevant snippets into the system prompt.

## 7) Queued chat + worker (optional)

Terminal A — API as usual. Terminal B — worker:

```bash
python -m scripts.run_message_worker
```

Enqueue a turn (returns immediately; assistant text is persisted when the worker finishes):

```bash
curl -X POST http://localhost:8000/v1/chat/queue \
  -H "Content-Type: application/json" \
  -d "{\"conversation_id\":\"demo\",\"agent_id\":\"BIANCA\",\"message\":\"queued hi\"}"
```

## 8) WebSocket protocol (`/ws/chat`)
Client sends JSON:

```json
{
  "conversation_id": "demo",
  "agent_id": "BIANCA",
  "message": "hello",
  "user_id": "optional-user"
}
```

Server sends:
- `{ "type": "start", "conversation_id": "...", "message_id": "..." }`
- `{ "type": "token", "text": "..." }` (many)
- `{ "type": "final", "conversation_id": "...", "message_id": "...", "text": "...", "usage": {...} }`

## 9) Azure VPS deployment (Docker-first)
Target: Ubuntu VM.

### On the VM
1. Install Docker + Docker Compose plugin.
2. Copy the `backend/` folder to the server (git clone, scp, etc.).
3. Run Neo4j:

```bash
cd backend
docker compose up -d
```

4. Run the API (two options):
- **Option A (recommended)**: containerize the API (add a `Dockerfile` + compose service later).
- **Option B**: run with systemd/venv as above.

### Networking / HTTPS
Put **Caddy** or **Nginx** in front for TLS and WebSocket proxying to `:8000`.
### Secrets
Store `GROQ_API_KEY` and `NEO4J_PASSWORD` as environment variables on the VM (and rotate them). For a more robust setup later, use Azure Key Vault.

