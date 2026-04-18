# NEXUS Step-by-Step Build Guide

This is an execution-first plan to build NEXUS from zero to a usable v1.

## Phase 0: Foundations

### Step 0.1 - Create repo structure
- Create folders: `app/`, `app/agents/`, `app/modules/`, `app/graph/`, `scripts/`, `mobile_app/`.
- Add base files: `app/main.py`, `app/config.py`, `app/workers.py`.
- Add `.env.example` and `docker-compose.yml`.

### Step 0.2 - Start infrastructure
- Run Neo4j, Redis, and Ollama in Docker.
- Confirm ports:
  - Neo4j Browser: `7474`
  - Neo4j Bolt: `7687`
  - Redis: `6379`
  - Ollama: `11434`

### Step 0.3 - Configure environment
- Create `.env` from `.env.example`.
- Set:
  - `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
  - `REDIS_URL`
  - `OLLAMA_URL`, `OLLAMA_MODEL`
  - `SECRET_KEY`

### Step 0.4 - Boot constraints/indexes
- Implement `scripts/init_graph.py`.
- Create indexes/constraints from design doc (Person uniqueness, Memory lookup, Concept lookup).
- Run once before app start.

---

## Phase 1: API + Ingestion (M1)

### Step 1.1 - Define core message schema
- Create a normalized message contract:
  - `id`, `user_id`, `agent_id`, `content`, `source`, `timestamp`, `seen`
- Keep this as the only internal message format.

### Step 1.2 - Implement `POST /api/message`
- Validate input.
- Normalize payload to internal schema.
- Push normalized message into Redis queue (`queue:messages`).
- Return ack with `msg_id`.

### Step 1.3 - Implement paste import endpoint
- Add `POST /api/paste-import`.
- Parse pasted chat text.
- Strip source metadata and normalize each line to message schema.
- Queue all parsed messages.

### Step 1.4 - Add session persistence
- Store conversation messages in SQLite (SQLModel).
- Implement `GET /api/history/{user_id}/{agent_id}`.

### Done criteria
- Sending message stores + queues in under target latency.
- History endpoint returns recent conversation reliably.

---

## Phase 2: Tone Engine (M2)

### Step 2.1 - Build analyzers
- Implement:
  - Formality scorer
  - Energy detector
  - Sentiment analyzer
  - Style fingerprint

### Step 2.2 - Build tone profile object
- Combine analyzer outputs into one profile.
- Store in Redis with TTL (30 min).

### Step 2.3 - Add BIANCA mood selector
- Implement deterministic mood selection from tone profile.
- Use safe fallback mood.

### Step 2.4 - Expose debug endpoint
- Add `GET /api/tone/{user_id}` for inspection and testing.

### Done criteria
- Every user message refreshes tone profile.
- Mood value available to orchestrator before reply generation.

---

## Phase 3: Entity + Ambiguity (M3)

### Step 3.1 - Extract entities
- Run NER on user text (names/events/concepts).
- Produce candidate entities list.

### Step 3.2 - Match graph candidates
- Query Neo4j with user-scoped fuzzy matching.
- Branch behavior:
  - 0 matches: create node
  - 1 match: link silently
  - 2+ matches: require disambiguation

### Step 3.3 - Implement resolution API
- Add `POST /api/ambiguity/resolve` with `{msg_id, chosen_node_id}`.
- Persist mapping and finalize graph link.

### Step 3.4 - Add client ambiguity event
- Emit WebSocket event type `ambiguity` with options list.

### Done criteria
- No unresolved ambiguous names remain in persisted graph writes.

---

## Phase 4: Orchestrator + Prompt Builder (M4)

### Step 4.1 - Build orchestrator pipeline
- Consume from message queue.
- Select target agent.
- Fetch tone + history + graph context.
- Build prompt and call LLM.

### Step 4.2 - Agent prompt templates
- Create persona-safe templates for:
  - BIANCA
  - ERIC
- Inject tone, memories, events, and recent chat history.

### Step 4.3 - Post-process and persist
- Save assistant response in SQLite.
- Write learned memory/entity/mood updates to Neo4j.

### Step 4.4 - Stream to client
- Implement WebSocket streaming token events and completion event.

### Done criteria
- Message can complete end-to-end: queue -> orchestrator -> LLM -> stream -> persistence.

---

## Phase 5: Graph Module (M5)

### Step 5.1 - Graph data access layer
- Implement graph helper module (`app/graph/neo4j.py`) with reusable read/write methods.

### Step 5.2 - Node writers
- Implement safe upsert/write functions for:
  - Person
  - Memory
  - Event
  - Concept
  - Mood

### Step 5.3 - Context readers
- Implement prompt-context queries:
  - Recent people
  - Unsurfaced memories
  - Upcoming events

### Done criteria
- Graph writes are idempotent where needed.
- Context fetch remains low-latency and user-scoped.

---

## Phase 6: Proactive Engine (M6)

### Step 6.1 - Scheduler base
- Start APScheduler in worker process.
- Register jobs:
  - ERIC daily concept push
  - Unseen message resend checker

### Step 6.2 - Quiet-hour policy
- Enforce user timezone + quiet window.
- Block proactive sends during quiet hours.

### Step 6.3 - Re-send logic
- Track outgoing unseen state in Redis.
- Re-send after TTL with max retry count and cooldown.

### Step 6.4 - Trigger API
- Add `POST /api/proactive/trigger` for test firing.
- Add `GET /api/proactive/queue/{user_id}` for visibility.

### Done criteria
- Proactive messages are timely, bounded, and policy-respecting.

---

## Phase 7: Agent Registry + Plugins

### Step 7.1 - Agent contract
- Define base interface each agent must implement.

### Step 7.2 - Registry endpoints
- Implement:
  - `GET /api/agents`
  - `POST /api/agents/register`

### Step 7.3 - Load built-in agents
- Register BIANCA and ERIC at startup.
- Keep plugin path open for future agents.

### Done criteria
- New agent can be registered without editing orchestrator core logic.

---

## Phase 8: User Config + Preferences

### Step 8.1 - Config storage
- Add user config storage for:
  - quiet hours
  - timezone
  - resend TTL
  - active agents

### Step 8.2 - Config APIs
- Implement:
  - `GET /api/config/{user_id}`
  - `POST /api/config/{user_id}`

### Step 8.3 - Runtime integration
- Ensure proactive engine and orchestrator consume latest config.

### Done criteria
- User preference updates are reflected without manual restarts.

---

## Phase 9: Flutter Frontend Integration

### Step 9.1 - Flutter app scaffold
- Create Flutter app in `mobile_app/`.
- Add dependencies: Riverpod, go_router, dio, web_socket_channel.
- Create base folders: `lib/core/`, `lib/features/`, `lib/shared/`.

### Step 9.2 - Build premium chat UI
- Build token-streaming chat list with typing and arrival animations.
- Add message composer with send states and retry handling.
- Add per-agent visual identity (color accents, header badges, microcopy tone).

### Step 9.3 - Agent switch + history
- Build agent switcher sheet/tab bar.
- Load per-agent history from backend.
- Keep independent drafts per active agent.

### Step 9.4 - Proactive inbox + seen flow
- Handle proactive WebSocket events in-app and inbox screen.
- Mark messages seen on viewport entry.
- Call `POST /api/message/{msg_id}/seen`.

### Step 9.5 - Settings and user controls
- Build settings screens for quiet hours, timezone, active agents.
- Wire `GET /api/config/{user_id}` and `POST /api/config/{user_id}`.
- Add inline validation and success/failure feedback.

### Done criteria
- Full reactive + proactive conversation works in Flutter app.
- UI is smooth at 60fps on common mid-range devices.

---

## Phase 10: Testing + Hardening

### Step 10.1 - E2E happy path tests
- User sends message, receives reply, history persists, graph updates.

### Step 10.2 - Edge-case tests
- Ambiguous names
- Empty/invalid payloads
- LLM timeout/failure
- Redis/Neo4j temporary unavailability

### Step 10.3 - Metrics and logs
- Track:
  - response latency
  - proactive delivery delay
  - ambiguity resolution rate
  - queue backlog

### Step 10.4 - Retry and DLQ
- Add retry policy for failed workers.
- Add dead-letter queue for unrecoverable events.

### Done criteria
- System recovers from common failures and exposes operational visibility.

---

## Recommended execution order
1. Phase 0
2. Phase 1
3. Phase 4 (minimal orchestrator)
4. Phase 2
5. Phase 3
6. Phase 5
7. Phase 6
8. Phase 7
9. Phase 8
10. Phase 9
11. Phase 10

---

## Note on architecture consistency
- Keep backend architecture docs as source of truth for APIs and data contracts.
- Keep Flutter app docs as source of truth for frontend UX, state flow, and screen modules.
