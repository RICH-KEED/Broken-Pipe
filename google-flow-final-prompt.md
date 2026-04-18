# Google Flow Final Prompt

Use this exact prompt in Google Flow:

---

You are a principal-level product strategist, mobile UX lead, and Flutter architect.

Create a complete, implementation-ready mobile product spec for **NEXUS** (self-hosted multi-agent AI companion platform).

## Objective
Design a premium **Flutter iOS/Android** app that feels like real texting with distinct agent personalities, while the backend remains the intelligence source of truth.

## Hard constraints (must follow)
1. Backend-first architecture: do not redesign backend core behavior.
2. Flutter-first frontend: no web-first assumptions, no WebView UX.
3. Explicit proactive notification system for **both BIANCA and ERIC**.
4. Distinct, premium visual language (not generic AI chat UI).
5. Personality clarity in UX:
   - BIANCA: warm, emotionally aware, relationship-led.
   - ERIC: concise, challenge-led, learning-focused.
6. Output must be directly usable by design + engineering teams.

## Product context
- Agents:
  - **BIANCA**: emotional companion, proactive check-ins, mood-based behavior, re-engagement when ignored.
  - **ERIC**: system design mentor, daily lesson pushes, accountability nudges.
- Intelligence layer:
  - tone mirroring,
  - ambiguity resolution (example: multiple "Akash"),
  - memory resurfacing,
  - proactive triggers with quiet-hours + cooldown controls.

## Backend assumptions
- REST + WebSocket APIs already exist.
- Token streaming occurs over WebSocket.
- Endpoints available for history, config, tone, agents, proactive, ambiguity resolution, and seen/read updates.

## Required v1 app capabilities
- Chat screen with live token streaming.
- Agent switcher with per-agent draft preservation.
- Proactive inbox timeline.
- In-app and background system notifications.
- Seen/read tracking.
- Quiet-hours + timezone settings.
- Inline ambiguity-resolution cards.

## Critical notification requirements
Design and specify notifications for both agents with:
- separate channels/categories (BIANCA vs ERIC),
- foreground behavior (in-app banner + chat/inbox insertion),
- background behavior (OS notification + deep-link into exact thread),
- offline behavior (queue + replay on reconnect),
- anti-spam controls (dedupe + cooldown + quiet-hours),
- style rules:
  - BIANCA copy = warm, personal, check-in tone,
  - ERIC copy = concise, lesson/challenge tone.

## Visual theme requirements
Produce a strong visual system with:
- dark-first high-contrast aesthetic,
- gradients + subtle glow + layered depth,
- motion specs for message entry, token reveal, proactive arrival, and agent switch,
- dual identity kits:
  - BIANCA palette: rose/coral warmth,
  - ERIC palette: blue/cyan clarity,
- typography recommendations with exact role mapping (display/body/mono),
- tokenized system: color, spacing, radius, elevation, motion durations.

## Flutter technical constraints
- Flutter 3 + Dart
- Riverpod
- go_router
- dio
- web_socket_channel
- freezed + json_serializable
- Hive (or equivalent) for local cache/preferences

## Output format (strict order)
Return exactly these sections:

1. **Executive Product Summary** (max 1 page)
2. **Information Architecture**
   - screen map
   - end-to-end user flows
3. **Visual Theme System**
   - design token table
   - BIANCA vs ERIC variant rules
4. **Screen-by-Screen UX Spec**
   - Chat
   - Agent Switcher
   - Proactive Inbox
   - Settings
   - Onboarding
5. **Notification Architecture Spec**
   - channel model
   - payload contract
   - trigger matrix
   - quiet-hours policy
   - deep-link behavior
   - offline and retry handling
6. **Flutter Project Architecture**
   - folder structure
   - feature modules
   - provider/state boundaries
7. **Backend Contract Mapping**
   - endpoint-to-feature matrix
   - WebSocket event contract table
8. **Execution Plan**
   - Phase 0 to Phase 10
   - done criteria per phase
9. **QA + Acceptance Checklist**
   - UX quality gates
   - reliability checks
   - notification reliability checks
10. **Top Risks + Mitigations**

## Response quality rules
- No generic boilerplate.
- Be concrete, specific, and implementation-ready.
- Prioritize shipping realism over abstract strategy.
- Keep emotional product identity central in every section.

Now generate the complete final spec.

---
