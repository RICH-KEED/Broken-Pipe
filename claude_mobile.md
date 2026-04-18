# NEXUS Mobile Final Spec
### Flutter App · Chat-First · Notification-Ready · v1.1

---

## 1. Product Purpose

NEXUS mobile exists to make BIANCA and ERIC feel like real contacts, not chatbot tools.

The app must deliver:
- emotional continuity,
- fast chat interaction,
- distinct agent identity,
- proactive communication initiated by agents.

Backend remains the intelligence core. Mobile is the primary user experience layer.

---

## 2. Core Problem

Most AI chat apps fail emotionally and behaviorally on mobile:
- they are reactive-only,
- agents feel interchangeable,
- memory is invisible,
- notifications feel generic or spammy,
- interaction does not feel like texting a real person.

NEXUS mobile solves this with a chat-native UX where proactive messages from BIANCA and ERIC are first-class product behavior.

---

## 3. UX Vision

Three words:
- Intimate
- Cinematic
- Fast

Targets:
- warm launch first paint under 1s,
- stable 60fps on mid-range devices,
- streaming starts immediately after send,
- proactive message delivery feels timely and personal.

---

## 4. Visual Direction

### 4.1 Aesthetic
- Dark-first premium interface.
- Soft gradients, subtle glow, layered depth.
- Rounded geometry, high readability, minimal chrome.

### 4.2 Typography
- Expressive display headers for identity.
- Highly readable body text for long chats.
- Slight style variation by active agent context.

### 4.3 Color Language
- BIANCA accents: rose/coral range.
- ERIC accents: blue/cyan range.
- Neutral surfaces: graphite/slate.
- Status colors:
  - delivered/seen: green
  - pending/streaming: amber
  - error/retry: red

### 4.4 Motion
- message enter: 120-180ms upward fade,
- token stream: smooth chunk reveal,
- agent switch: gradient crossfade + header morph,
- proactive arrival: subtle pulse/slide, never aggressive pop.

---

## 5. Required Screens

### 5.1 Chat Screen (P0)
- conversation thread with clean bubble hierarchy,
- token streaming row and typing indicator,
- smart composer with send/retry/disabled states,
- inline ambiguity cards for resolution events,
- discreet seen/read indicators.

### 5.2 Agent Switcher (P0)
- one-tap switch between BIANCA and ERIC,
- each card includes avatar, state, last activity,
- preserve unsent draft per agent.

### 5.3 Proactive Inbox (P1)
- timeline of agent-initiated messages,
- grouped by agent/time,
- one tap to jump into full chat context.

### 5.4 Settings (P1)
- quiet hours,
- timezone,
- active agents,
- resend behavior tuning.

### 5.5 Onboarding (P2)
- user name,
- backend URL for self-hosted mode,
- initial agent preference.

---

## 6. Notifications (Explicit Requirement)

NEXUS must send notifications for proactive messages from both BIANCA and ERIC.

### 6.1 Notification Channels
- BIANCA channel: relationship and check-in messages.
- ERIC channel: lesson and practice nudges.

### 6.2 Notification Types
- foreground in-app banners,
- local system notifications while app is backgrounded,
- optional remote push path for hosted deployment.

### 6.3 Behavior Rules
- obey quiet hours and timezone settings,
- enforce cooldown and anti-spam limits,
- include deep link target into exact chat thread,
- mark notification state as opened/dismissed for analytics,
- dedupe repeated notifications for the same event.

### 6.4 Message Style
- BIANCA notifications: warm, conversational, emotionally aware.
- ERIC notifications: concise, challenge-oriented, lesson-focused.

### 6.5 Delivery Guarantees
- if app foreground: show in-app event + insert into chat/inbox,
- if app background: show OS notification,
- if offline: queue and deliver on reconnect with timestamp context.

---

## 7. Interaction Rules

- one clear primary action per screen,
- preserve scroll position and drafts,
- keep advanced controls secondary,
- avoid visual overload,
- maintain conversation continuity when switching agents.

---

## 8. Flutter Technical Architecture

Stack:
- Flutter 3 + Dart
- Riverpod
- go_router
- dio
- web_socket_channel
- freezed + json_serializable
- Hive (or equivalent) for local cache/preferences

Suggested module layout:
- lib/core: theme, routing, networking, shared services
- lib/features/chat
- lib/features/agents
- lib/features/notifications
- lib/features/settings

Backend integration:
- WebSocket for chat stream and proactive events
- HTTP for history, config, agent metadata, ambiguity resolution

---

## 9. v1 Scope

In scope:
- reactive chat,
- agent switching,
- proactive inbox,
- proactive notifications for BIANCA and ERIC,
- seen receipts,
- quiet-hours-aware behavior.

Out of scope:
- voice/video,
- graph explorer on mobile,
- multi-account,
- native SMS/WhatsApp integration,
- on-device LLM inference.

---

## 10. Success Metrics

- D1/D7 retention,
- proactive open-to-reply rate,
- notification-to-chat conversion,
- seen-to-reply conversion,
- crash-free sessions,
- p95 frame time and input latency,
- p95 proactive delivery delay.

---

## 11. Acceptance Checklist

Build is accepted only if:
- app feels smooth on mid-range Android and iPhone,
- chat stream is stable on weak network,
- BIANCA and ERIC identity is clearly distinguishable,
- proactive notifications from both agents are reliable,
- quiet hours and cooldown logic are correctly enforced,
- dark theme readability is strong in long sessions.

---

*Final version: 1.1 · Mobile · Flutter · Backend-aligned · Notification-ready*
