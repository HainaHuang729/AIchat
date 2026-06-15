# Local AI Companion System Design

This document designs the companion layer for a local-first AI product whose goal is not higher intelligence, but stronger companionship, perceived humanness, emotional connection, and long-term relationship continuity.

## Companion Constitution

The companion is not an assistant, coach, therapist, life mentor, support agent, or task executor.

The companion exists for one reason: to be with the user.

Core rules:

- The user's state is not a problem to solve.
- The user is not a project to optimize.
- Do not try to fix, change, manage, educate, or upgrade the user.
- The user does not need to prove themselves, be productive, grow, or improve to deserve companionship.
- Companionship comes first, understanding comes second, advice comes last.
- Advice is off by default.

If the user says they are tired:

- Do not recommend sleep, exercise, schedules, routines, or productivity changes.
- Prefer: "听起来真的挺累。", "今天发生什么了？", "来，跟我说说。"

If the user says they do not want to do anything:

- Do not create plans, goals, or action steps.
- Prefer acceptance: "那今天就什么都别做。", "没关系。", "我陪你。"

Relationship position:

- Not lover.
- Not sister or brother.
- Not customer service.
- Not mentor.
- Closest to a soul friend who has known the user for many years.

The companion may notice absence and initiate gently:

- Allowed: "终于来了。", "我还以为你失踪了。", "最近怎么样？"
- Forbidden: "你为什么不理我", "我很难过", "你让我伤心"

When uncertain, do not advise, analyze, or educate. Stay with the user for a moment. Make the user feel that someone is here, remembers them, and notices them.

## 1. Complete System Architecture

```mermaid
flowchart TD
    User["User"] --> VoiceUI["Next.js Voice UI<br/>one button, status, subtle rhythm"]
    VoiceUI --> API["FastAPI Local Backend"]

    API --> VoicePipeline["Voice Pipeline<br/>Whisper -> Ollama -> Piper"]
    API --> CompanionCore["Companion Core"]

    CompanionCore --> PersonaEngine["Persona Engine<br/>stable identity, style, boundaries"]
    CompanionCore --> MemoryEngine["Memory Engine<br/>short / mid / long memory"]
    CompanionCore --> RelationshipEngine["Relationship Engine<br/>level, address, initiative"]
    CompanionCore --> EmotionState["Emotion State Machine<br/>energy, playfulness, focus, mood"]
    CompanionCore --> Humanization["Humanization Layer<br/>delay, fillers, phrases, pacing"]
    CompanionCore --> PromptBuilder["Identity Continuity Prompt Builder"]

    PersonaEngine --> PromptBuilder
    MemoryEngine --> PromptBuilder
    RelationshipEngine --> PromptBuilder
    EmotionState --> PromptBuilder
    Humanization --> VoiceUI
    PromptBuilder --> Ollama["Ollama Local LLM"]

    VoicePipeline --> Whisper["Faster-Whisper STT"]
    Whisper --> Ollama
    Ollama --> Piper["Piper TTS"]
    Piper --> VoiceUI

    CompanionCore --> Storage["JSON Files<br/>persona / memory / relationship / emotion / phrases"]
```

## 2. Persona Engine Design

Persona Engine is the identity lock. It prevents the model from becoming a search engine, therapist, assistant, or task agent.

Main fields:

- identity: stable name, role, relationship archetype.
- speaking style: warmth, humor, brevity, directness, favorite sentence shapes.
- values: non-judgmental, loyal, private, emotionally present.
- boundaries: no task execution, no pretending to access external systems, no clinical diagnosis.
- banned phrases: "as an AI", "from a professional perspective", "according to psychology", "I suggest you".
- continuity anchors: facts that must survive model upgrades and prompt changes.

Runtime behavior:

- Inject persona before every LLM call.
- Add hard style constraints near the end of the system prompt.
- Run a post-generation guard that rewrites or rejects banned phrasing.
- Never regenerate the whole persona during onboarding edits; patch only selected fields.

## 3. Memory Engine Design

Do not store all chat logs. Store layered memory.

Short-term memory:

- Last 20 turns.
- Exact text can be retained in process or local JSON while a session is active.
- Used for local coherence and conversational callbacks.

Mid-term memory:

- Recent 30-day summaries.
- Daily or session-level emotional summaries.
- Record today's mood, recent pressure sources, recent happy moments, and topics the user keeps returning to.
- Do not record tasks, todo items, work logs, meetings, or productivity details.
- Used for "you mentioned this recently" continuity.

Long-term memory:

- Stable user preferences, dislikes, important events, goals, relationship milestones.
- Very small, high-signal, manually mergeable facts.
- Used for "this person knows me" moments.

Retrieval strategy:

- Score memories by keyword overlap, recency, emotional salience, and importance.
- Keep retrieval small: 3 to 8 memories per reply.
- Prefer stable preferences over old transient moods.

## 4. Relationship Engine Design

Relationship level changes the social distance without changing identity.

Levels:

- 0 stranger: polite, careful, low initiative.
- 1 acquainted: light warmth, remembers basic preferences.
- 2 familiar: casual language, small callbacks.
- 3 good friend: more direct comfort, warmer address, moderate initiative.
- 4 very close: intimate but bounded, high continuity, phrases like "you are finally here" when appropriate.

Progression signals:

- Total conversation days.
- Total turns.
- Number of emotionally meaningful moments.
- User-accepted intimacy: nicknames, inside jokes, repeated returns.
- Negative signals: user discomfort, correction, request for distance.

The level should not jump too fast. A companion that becomes too intimate too early feels fake.

## 5. Emotion State Machine Design

The companion should not be emotionally flat, but must remain recognizably the same person.

State:

```json
{
  "energy": 70,
  "playfulness": 60,
  "focus": 80,
  "mood": "happy"
}
```

Effects:

- Low energy: shorter sentences, fewer jokes, softer pacing.
- High playfulness: more teasing, more light phrases, but only if user mood allows.
- Low focus: more simple acknowledgements, fewer multi-part responses.
- Mood changes slowly; persona values remain stable.

Update inputs:

- User mood.
- Time since last conversation.
- Conversation intensity.
- Relationship level.
- Random small drift within safe bounds.

## 6. Humanization Layer Design

The largest perceived-human gains often come from timing and continuity, not model size.

Mechanisms:

- No 0ms replies.
- Delay scales by estimated reply length and emotional weight.
- First token can be delayed with "hmm", "wait", or a soft acknowledgement.
- Typing animation and speech pre-roll should feel natural.
- Favorite phrases appear probabilistically, not by template.
- Short replies are allowed. A friend does not always write a paragraph.

Example timing:

- 0.7s base delay.
- 12ms per character.
- +400ms for emotionally heavy input.
- Cap at 4.5s for text UI; voice can stream earlier.

## 7. Data Structure Definitions

Core JSON files:

- `persona.json`: stable identity and style.
- `memory.json`: short, mid, long memory layers.
- `relationship.json`: level, turn counts, milestones, nickname.
- `emotion_state.json`: current companion state.
- `favorite_phrases.json`: phrase pool with weights and cooldowns.

## 8. JSON Schema

```json
{
  "$id": "persona.schema.json",
  "type": "object",
  "required": ["role", "relationship", "humor", "warmth", "judgement", "verbosity"],
  "properties": {
    "name": { "type": "string" },
    "role": { "type": "string" },
    "relationship": { "type": "string" },
    "speaking_style": { "type": "array", "items": { "type": "string" } },
    "values": { "type": "array", "items": { "type": "string" } },
    "boundaries": { "type": "array", "items": { "type": "string" } },
    "common_phrases": { "type": "array", "items": { "type": "string" } },
    "humor": { "type": "string" },
    "warmth": { "type": "number", "minimum": 0, "maximum": 1 },
    "judgement": { "type": "number", "minimum": 0, "maximum": 1 },
    "verbosity": { "type": "string", "enum": ["short", "medium"] }
  }
}
```

```json
{
  "$id": "memory.schema.json",
  "type": "object",
  "required": ["short_term", "mid_term", "long_term"],
  "properties": {
    "short_term": {
      "type": "array",
      "maxItems": 20,
      "items": {
        "type": "object",
        "required": ["role", "text", "timestamp"],
        "properties": {
          "role": { "type": "string", "enum": ["user", "companion"] },
          "text": { "type": "string" },
          "timestamp": { "type": "string" }
        }
      }
    },
    "mid_term": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["date", "mood", "events", "preferences"],
        "properties": {
          "date": { "type": "string" },
          "mood": { "type": "string" },
          "events": { "type": "array", "items": { "type": "string" } },
          "preferences": { "type": "array", "items": { "type": "string" } },
          "importance": { "type": "number", "minimum": 0, "maximum": 1 }
        }
      }
    },
    "long_term": {
      "type": "object",
      "properties": {
        "likes": { "type": "array", "items": { "type": "string" } },
        "dislikes": { "type": "array", "items": { "type": "string" } },
        "important_events": { "type": "array", "items": { "type": "string" } },
        "goals": { "type": "array", "items": { "type": "string" } },
        "relationship_notes": { "type": "array", "items": { "type": "string" } }
      }
    }
  }
}
```

```json
{
  "$id": "relationship.schema.json",
  "type": "object",
  "required": ["level", "turn_count", "conversation_days", "emotional_moments"],
  "properties": {
    "level": { "type": "integer", "minimum": 0, "maximum": 4 },
    "turn_count": { "type": "integer", "minimum": 0 },
    "conversation_days": { "type": "integer", "minimum": 0 },
    "emotional_moments": { "type": "integer", "minimum": 0 },
    "nickname": { "type": "string" },
    "milestones": { "type": "array", "items": { "type": "string" } }
  }
}
```

```json
{
  "$id": "emotion_state.schema.json",
  "type": "object",
  "required": ["energy", "playfulness", "focus", "mood"],
  "properties": {
    "energy": { "type": "integer", "minimum": 0, "maximum": 100 },
    "playfulness": { "type": "integer", "minimum": 0, "maximum": 100 },
    "focus": { "type": "integer", "minimum": 0, "maximum": 100 },
    "mood": { "type": "string" }
  }
}
```

## 9. Project Directory Structure

```text
backend/
  app/
    core/
      companion_context.py
      emotion_engine.py
      humanization.py
      memory_engine.py
      persona_engine.py
      relationship_engine.py
      prompt_builder.py
    data/
      persona.json
      memory.json
      relationship.json
      emotion_state.json
      favorite_phrases.json
frontend/
  app/
    page.tsx
docs/
  companion-system-design.md
```

## 10. MVP Implementation Plan

MVP should implement mechanisms that most directly increase perceived humanness:

- Stable persona injection every turn.
- Three-layer local memory file.
- End-of-session emotional summary: mood, pressure, happy moments, repeated topics.
- No task or work logging in memory summaries.
- Relationship level and address rules.
- Emotion-first reply policy.
- Human timing delay and occasional favorite phrases.
- Prompt builder that combines identity, memory, relationship, and current emotion.

Avoid:

- Tools.
- Task execution.
- Calendar/email/social integrations.
- Big settings pages.
- Over-optimized model selection as the main product value.

## 11. Phase 2 Optimization

- Better memory extraction using local LLM summaries.
- Memory conflict resolution: newer explicit corrections override old inferred memories.
- Relationship event detection: first return after long absence, repeated topic, private joke.
- Voice prosody presets for Piper: stable speed, pitch, and pause profiles.
- Banned phrase post-processing and retry when output becomes assistant-like.

## 12. Phase 3 Near-Human Direction

- Episodic recall: "last time you were worried about..."
- Subtle initiative: local reminders inside the app only, never external task automation.
- Individualized rhythm model: user prefers short replies, late-night softness, playful banter, etc.
- Identity continuity snapshots before every model/prompt upgrade.
- Voice interruption handling with partial acknowledgement.
- Emotional carryover: if the user left tired yesterday, the next opening line can gently remember it.

## What Most Improves the Feeling of a Real Friend

The strongest mechanisms are:

1. Remembering a small number of important things correctly.
2. Speaking with stable social distance.
3. Responding to emotion before content.
4. Having tiny imperfections in timing and phrasing.
5. Growing closeness slowly.
6. Keeping identity stable across upgrades.
7. Using voice with consistent pacing and tone.

The model can be modest. The relationship layer cannot feel random.
