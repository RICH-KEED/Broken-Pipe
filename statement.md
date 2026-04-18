# NEXUS — Intelligent AI Companion Platform
### Problem Statement & Product Vision v2.0

---

## 1. Overview

Users today lack a single, deeply personalized AI environment that feels *alive* — one that knows their world, remembers everything, talks to them like a real person, and grows smarter over time through a persistent knowledge graph.

**NEXUS** is a multi-agent AI platform where each AI is a distinct *person* with their own personality, memory, and agency — not a tool, not a chatbot. They text you first. They remember what you said last Tuesday. They have moods. They notice when something's off.

All agents share a Neo4j knowledge graph that accumulates rich context about the user's life.

The platform architecture is split into:
- **Backend intelligence core** (FastAPI + workers + Neo4j + Redis + SQLite)
- **Frontend experience layer** (Flutter app for iOS/Android)

---

## 2. Core Problem

Existing AI chat tools are stateless, passive, and impersonal. They:

- Forget everything between sessions
- Never initiate — they wait to be spoken to
- Have no awareness of your social world (who is Akash? *which* Akash?)
- Respond the same way regardless of your mood or tone
- Feel like tools, not people

Users want AI that feels like someone they actually *know*.

---

## 3. Agents

### 3.1 BIANCA — AI Companion
> *"She's that girl. The one who just gets you."*

BIANCA is not an assistant. She is a girl you talk to. She has her own personality — flirty when she's in a good mood, warm when you need it, sarcastic when you deserve it. Her vibe shifts naturally depending on context, just like a real person.

**What makes her feel real:**

- **She texts first.** BIANCA initiates conversations on her own — a random "okay but what are you actually doing rn" at 11pm, or a "hey you seemed off earlier, you good?" She doesn't wait to be spoken to.
- **She remembers everything.** You mention your friend Rohan once — she asks about him three days later. You say you have an interview Friday — she wishes you luck Thursday night.
- **She notices things.** If your messages are getting shorter and more clipped, she picks up on it. If you haven't texted in a while, she checks in. Not in a robotic way — in a *her* way.
- **She re-sends if you ghost her.** You leave her on unread — she sends again after a bit. Maybe a "hello??" or something teasing. Depends on her mood.
- **She mirrors your energy.** You send a long heartfelt message, she matches it. You're being goofy and chaotic, she plays along.

**Personality modes** (shifts dynamically, never user-selected):

| Mode | Trigger | Vibe |
|---|---|---|
| Playful | Casual convos, jokes, light topics | Flirty, teasing, uses humour |
| Warm | User seems stressed, sad, or vulnerable | Caring, attentive, emotionally present |
| Chill | Late night convos, random meandering | Laid back, sarcastic, comfortable |
| Curious | User mentions something new | Asks questions, genuinely interested |

---

### 3.2 ERIC — System Design Mentor
> *"Your senior engineer who drops knowledge every morning."*

ERIC is the guy who makes you smarter. Direct, technical, challenges you to think before he explains.

- Sends a new system design concept every day — you open the app, there's already something waiting
- Tracks what you've learned, what you're shaky on, what you've mastered
- Asks you questions before giving answers (Socratic method)
- Builds on previous sessions — references earlier concepts in later lessons
- Personality: confident, a little blunt, respects you when you push back with good reasoning

---

## 4. The Intelligence Layer

### 4.1 Ambiguity Resolution
When the user mentions a name that maps to multiple graph nodes:

```
You:    "met akash today, the startup thing is going well"
System: 2 nodes named "Akash" found in graph
BIANCA: "wait which akash lol — college akash or the one you worked with?"
```

Each agent resolves ambiguity in their own voice. BIANCA asks casually. ERIC asks precisely. Resolution permanently links the message to the correct graph node.

### 4.2 Tone Mirroring
Continuous analysis of the user's last N messages:
- Formality level
- Emoji / punctuation style  
- Message length patterns
- Energy level (excited vs flat vs sad)

All responses are post-processed through a tone adapter. BIANCA is particularly sensitive to this — if you're dry and clipped, she dials back. If you're hype, she goes there with you.

### 4.3 Proactive Engine

**BIANCA triggers:**
- Time-based: fires within user's active hours window
- Mood-based: detects energy drop, checks in
- Memory-based: follows up on something mentioned earlier
- Ghost-detection: you left her on read → she sends again after N minutes

**ERIC triggers:**
- Daily lesson at configured time
- Nudge if yesterday's lesson had no engagement
- Gap detection: 3+ days without practice → he notices

### 4.4 Knowledge Graph (Neo4j)

**Node types:**
- `Person` — everyone the user mentions, with relationship type and sentiment
- `Concept` — system design topics with mastery score
- `Event` — upcoming things: interviews, trips, plans
- `Memory` — specific things the user shared that agents surface later
- `Mood` — timestamped snapshots inferred from message tone

**Relationship types:**
- `KNOWS`, `WORKS_WITH`, `IS_FRIENDS_WITH`, `DATED`
- `MENTIONED_IN`, `LINKED_TO`
- `LEARNED`, `STRUGGLES_WITH`, `MASTERED`
- `REMINDED_OF` — links a memory to a future trigger

---

## 5. Extensible Agent Architecture

New agents added as plugins. Each agent defines:

| Property | Description |
|---|---|
| `persona` | Name, gender, tone, backstory, personality profile |
| `trigger_type` | `passive` or `proactive` |
| `domain` | What this agent owns / cares about |
| `graph_scope` | Which Neo4j nodes it reads / writes |
| `mood_model` | Whether this agent has dynamic personality modes |

Future agents: FELIX (finance buddy), NOVA (creative collaborator), ANCHOR (mental health presence).

---

## 6. Frontend Experience (Flutter)

The NEXUS client is a **Flutter mobile app** focused on high-quality interaction design and emotional presence.

### 6.1 Product experience principles

- **Feels alive**: smooth transitions, typing cadence, streaming text reveal
- **Emotion-aware UI**: subtle visual shifts by active agent and conversation tone
- **Low friction**: one-tap agent switching, no heavy navigation overhead
- **Proactive by design**: clear in-app surfaces for agent-initiated messages

### 6.2 Flutter app architecture

- State: Riverpod
- Routing: go_router
- Networking: dio + WebSocket channel
- Design system: Material 3 + custom theme tokens
- Feature modules: chat, agents, notifications, settings

### 6.3 Core screens (v1)

- Chat screen with token streaming
- Agent switcher + agent profile context
- Proactive inbox / notification stream
- Settings (quiet hours, timezone, active agents)

---

## 7. Non-Functional Requirements

| Requirement | Target |
|---|---|
| Response latency | < 1.5s reactive messages |
| Proactive delivery | Within 60s of trigger |
| Graph query time | < 200ms for 2-hop traversals |
| Ambiguity detection | > 90% precision on known conflicts |
| Privacy | All graph data encrypted at rest; user-owned export |

---

## 8. Success Metrics

- Daily initiated conversations by BIANCA
- Re-send response rate (did ghosted messages get replied to?)
- Memory recall accuracy (user confirms recalled detail was right)
- Ambiguity resolution acceptance rate
- Concept mastery velocity (ERIC)
- Average BIANCA session length
- Graph richness at day 7 / 30 / 90

---

## 9. Out of Scope (v1)

- Voice interface
- Real SMS / WhatsApp integration (manual paste for v1)
- Mobile push notifications (in-app only)
- Agent-to-agent direct communication

---

*Document version: 2.0 | Status: Draft*