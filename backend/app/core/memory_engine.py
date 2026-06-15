from __future__ import annotations

import re
from datetime import date

from app.core.companion_models import MemoryStore, MemoryTurn
from app.core.storage import read_json, write_json

MEMORY_FILE = "memory.json"
SHORT_TERM_LIMIT = 20
MID_TERM_LIMIT = 30

TASK_OR_WORK_TERMS = [
    "task",
    "todo",
    "deadline",
    "meeting",
    "project",
    "work",
    "\u4efb\u52a1",
    "\u5de5\u4f5c",
    "\u9879\u76ee",
    "\u4f1a\u8bae",
    "\u622a\u6b62\u65e5\u671f",
    "\u5f85\u529e",
]


def load_memory() -> dict:
    memory = read_json(MEMORY_FILE, None)
    if not isinstance(memory, dict):
        memory = MemoryStore().to_dict()
        write_json(MEMORY_FILE, memory)
    memory.setdefault("short_term", [])
    memory.setdefault("mid_term", [])
    memory.setdefault("long_term", {})
    return memory


def add_turn(role: str, text: str) -> dict:
    memory = load_memory()
    memory["short_term"].append(MemoryTurn(role=role, text=text).to_dict())
    memory["short_term"] = memory["short_term"][-SHORT_TERM_LIMIT:]
    write_json(MEMORY_FILE, memory)
    return memory


def add_mid_term_summary(mood: str, events: list[str], preferences: list[str], importance: float = 0.5) -> dict:
    memory = load_memory()
    memory["mid_term"].append(
        {
            "date": date.today().isoformat(),
            "mood": mood,
            "events": events,
            "preferences": preferences,
            "importance": max(0, min(1, importance)),
        }
    )
    memory["mid_term"] = memory["mid_term"][-30:]
    write_json(MEMORY_FILE, memory)
    return memory


def add_emotional_session_summary(
    today_mood: str,
    pressure_sources: list[str],
    happy_moments: list[str],
    repeated_topics: list[str],
    importance: float = 0.7,
) -> dict:
    memory = load_memory()
    summary = {
        "date": date.today().isoformat(),
        "type": "emotional_summary",
        "today_mood": _clean_text(today_mood),
        "pressure_sources": _filter_emotional_items(pressure_sources),
        "happy_moments": _filter_emotional_items(happy_moments),
        "repeated_topics": _filter_emotional_items(repeated_topics),
        "importance": max(0, min(1, importance)),
    }
    memory["mid_term"].append(summary)
    memory["mid_term"] = memory["mid_term"][-MID_TERM_LIMIT:]
    write_json(MEMORY_FILE, memory)
    return memory


def retrieve_relevant_memories(user_text: str, limit: int = 6) -> list[dict]:
    memory = load_memory()
    query_terms = _terms(user_text)
    scored: list[tuple[float, dict]] = []

    for item in memory.get("mid_term", []):
        text = " ".join(_memory_item_text_parts(item))
        scored.append((_score(text, query_terms, item.get("importance", 0.5)), {"type": "mid_term", **item}))

    long_term = memory.get("long_term", {})
    for key, values in long_term.items():
        if isinstance(values, list):
            for value in values:
                scored.append((_score(value, query_terms, 0.8), {"type": "long_term", "field": key, "text": value}))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for score, item in scored[:limit] if score > 0]


def memory_prompt_block(memories: list[dict]) -> str:
    short_term = short_term_prompt_block()
    if not memories:
        return f"{short_term}\nRelevant memory:\n- none yet"
    lines = ["Relevant memory:"]
    for item in memories:
        if item.get("type") == "long_term":
            lines.append(f"- long_term/{item.get('field')}: {item.get('text')}")
        elif item.get("type") == "emotional_summary":
            pressure = "; ".join(item.get("pressure_sources", []))
            happy = "; ".join(item.get("happy_moments", []))
            topics = "; ".join(item.get("repeated_topics", []))
            lines.append(
                f"- {item.get('date')}: mood={item.get('today_mood')}; "
                f"pressure={pressure}; happy={happy}; repeated_topics={topics}"
            )
        else:
            events = "; ".join(item.get("events", []))
            preferences = "; ".join(item.get("preferences", []))
            lines.append(f"- {item.get('date')}: mood={item.get('mood')}; events={events}; preferences={preferences}")
    return f"{short_term}\n" + "\n".join(lines)


def short_term_prompt_block(limit: int = 8) -> str:
    memory = load_memory()
    turns = memory.get("short_term", [])[-limit:]
    if not turns:
        return "Recent conversation:\n- none yet"
    lines = ["Recent conversation:"]
    for turn in turns:
        role = "用户" if turn.get("role") == "user" else "缪缪"
        text = _clean_text(str(turn.get("text", "")))[:180]
        if text:
            lines.append(f"- {role}: {text}")
    return "\n".join(lines)


def _memory_item_text_parts(item: dict) -> list[str]:
    if item.get("type") == "emotional_summary":
        return (
            [item.get("today_mood", "")]
            + item.get("pressure_sources", [])
            + item.get("happy_moments", [])
            + item.get("repeated_topics", [])
        )
    return item.get("events", []) + item.get("preferences", []) + [item.get("mood", "")]


def _filter_emotional_items(items: list[str]) -> list[str]:
    cleaned = []
    for item in items:
        text = _clean_text(item)
        if text and not _looks_like_task_or_work(text):
            cleaned.append(text)
    return cleaned[:8]


def _clean_text(text: str) -> str:
    return " ".join(str(text).strip().split())


def _looks_like_task_or_work(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in TASK_OR_WORK_TERMS)


def _terms(text: str) -> set[str]:
    lowered = text.lower()
    return {token for token in re.split(r"\W+", lowered) if len(token) >= 2}


def _score(text: str, query_terms: set[str], importance: float) -> float:
    if not text:
        return 0
    memory_terms = _terms(text)
    overlap = len(query_terms & memory_terms)
    return overlap + importance
