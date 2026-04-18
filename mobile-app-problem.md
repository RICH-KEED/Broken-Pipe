# NEXUS Mobile App Problem Statement

## 1. Why This App Exists

Current AI chat apps feel like tools, not people. They are reactive, generic, and forgetful.

NEXUS mobile must feel like a living social app where:
- agents feel distinct and emotionally present,
- memory is visible in subtle ways,
- proactive messages feel natural, not spammy,
- conversations feel premium and personal.

## 2. Core Mobile Product Problem

Users do not just want answers. They want continuity, presence, and emotional context.

Most chat UIs fail because they:
- look interchangeable,
- flatten all agents into one tone,
- hide memory intelligence,
- provide no emotional feedback loop,
- treat notifications as utility instead of relationship signals.

NEXUS mobile solves this by making the UI itself an extension of agent personality and relationship state.

## 3. UX Vision (How It Should Feel)

Three words:
- Intimate
- Cinematic
- Fast

Experience targets:
- first paint under 1 second on warm launch,
- fluid 60fps scrolling and transitions,
- token streaming that feels like live typing,
- proactive messages that feel thoughtful and timed.

## 4. Visual Direction (How It Will Look)

## 4.1 Overall aesthetic
- Dark-first, high-contrast, premium interface.
- Soft gradients, subtle glow layers, and depth cards.
- Rounded geometry with clean spacing rhythm.
- Minimal clutter: one primary action per surface.

## 4.2 Typography
- Display style: bold, expressive for headers/agent names.
- Body style: highly readable for long conversation sessions.
- Tone shift in typography weight based on agent context (example: ERIC more structured, BIANCA more fluid).

## 4.3 Color language
- BIANCA accent: warm rose/pink family.
- ERIC accent: cool blue/cyan family.
- Neutral surfaces: deep graphite/slate.
- Status colors:
  - success (delivered/seen): green
  - pending/streaming: amber
  - caution/error: red

## 4.4 Motion language
- Message enter animation: short upward fade (120-180ms).
- Token stream: smooth chunk reveal, not character flicker.
- Agent switch: gradient crossfade + header morph.
- Proactive event: subtle pulse + slide, never aggressive pop.

## 5. Primary Screens

## 5.1 Chat Screen (Core)
- Large conversation pane with clear user/agent bubble contrast.
- Streaming response row with live typing indicator.
- Smart composer:
  - multiline input,
  - send, retry, and disabled states,
  - context hint chips (optional follow-up prompts).
- Read receipt and seen state shown discreetly.

## 5.2 Agent Switcher
- Bottom sheet or tab rail with rich agent cards.
- Each card shows:
  - avatar,
  - current mood/state,
  - last interaction time,
  - quick summary line.
- Switching preserves draft text per agent.

## 5.3 Proactive Inbox
- Dedicated timeline for agent-initiated messages.
- Grouped by agent and time window.
- One-tap jump into full chat context.

## 5.4 Settings
- Quiet hours range selector.
- Timezone selector.
- Active agent toggles.
- Re-send behavior controls.

## 6. Interaction Design Rules

- Never overwhelm the user with multiple competing actions.
- Keep cognitive load low: one clear next step.
- Preserve continuity: restore scroll position, drafts, and recent context.
- Defer advanced controls behind secondary panels.

## 7. Personalization Layer (UI + Behavior)

UI adapts to relationship state:
- agent accent intensity increases with engagement,
- mood chip updates as tone engine changes,
- microcopy reflects persona without breaking readability.

Behavior adapts to user rhythm:
- proactive timing obeys quiet hours and cooldown,
- conversation suggestions match recent energy level.

## 8. Technical Frontend Approach (Flutter)

Recommended stack:
- Flutter 3 + Dart
- Riverpod for state
- go_router for navigation
- dio for API
- web_socket_channel for streaming
- freezed/json_serializable for typed models

Feature modules:
- `chat`
- `agents`
- `notifications`
- `settings`
- shared `core` for theme/network/router

## 9. v1 Scope

In scope:
- reactive chat with token streaming,
- agent switcher,
- proactive inbox,
- seen receipts,
- settings for quiet hours/timezone.

Out of scope:
- voice chat,
- video/avatar rendering,
- on-device LLM inference,
- external SMS/WhatsApp native sync.

## 10. Success Metrics (Mobile)

- D1 and D7 return rate
- average session duration
- proactive open-to-reply rate
- seen-to-reply conversion
- crash-free sessions
- p95 frame render time and input latency

## 11. Build Acceptance Checklist

A build is acceptable only if:
- app feels smooth on mid-range Android and iPhone devices,
- chat streaming is stable on weak network,
- agent identity is visually clear,
- proactive messages are useful and non-spammy,
- dark theme readability is excellent for long sessions.
