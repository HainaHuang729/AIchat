from __future__ import annotations

from app.core.companion_models import EmotionState
from app.core.storage import read_json, write_json

EMOTION_FILE = "emotion_state.json"

TIRED_WORDS = ["\u7d2f", "\u75b2\u60eb", "tired", "exhausted"]
SAD_WORDS = ["\u96be\u8fc7", "\u4f24\u5fc3", "sad", "down"]
STRESSED_WORDS = ["\u538b\u529b", "\u7126\u8651", "stressed", "anxious"]
NOTHING_WORDS = ["\u4ec0\u4e48\u90fd\u4e0d\u60f3\u505a", "\u4e0d\u60f3\u52a8", "do not want to do anything"]
HAPPY_WORDS = ["\u5f00\u5fc3", "\u9ad8\u5174", "happy", "great"]


def load_emotion_state() -> dict:
    state = read_json(EMOTION_FILE, None)
    if not isinstance(state, dict):
        state = EmotionState().to_dict()
        write_json(EMOTION_FILE, state)
    return state


def update_emotion_state(user_text: str) -> dict:
    state = load_emotion_state()
    mood = detect_user_mood(user_text)

    if mood in {"tired", "sad", "stressed", "empty"}:
        state["energy"] = _clamp(int(state.get("energy", 70)) - 4)
        state["playfulness"] = _clamp(int(state.get("playfulness", 60)) - 8)
        state["focus"] = _clamp(int(state.get("focus", 80)) + 4)
        state["mood"] = "soft"
    elif mood == "happy":
        state["energy"] = _clamp(int(state.get("energy", 70)) + 3)
        state["playfulness"] = _clamp(int(state.get("playfulness", 60)) + 5)
        state["mood"] = "bright"
    else:
        state["energy"] = _drift(int(state.get("energy", 70)), 70)
        state["playfulness"] = _drift(int(state.get("playfulness", 60)), 60)
        state["focus"] = _drift(int(state.get("focus", 80)), 80)
        state["mood"] = state.get("mood", "calm")

    write_json(EMOTION_FILE, state)
    return state


def detect_user_mood(user_text: str) -> str:
    lowered = user_text.lower()
    if any(word in lowered for word in NOTHING_WORDS):
        return "empty"
    if any(word in lowered for word in TIRED_WORDS):
        return "tired"
    if any(word in lowered for word in SAD_WORDS):
        return "sad"
    if any(word in lowered for word in STRESSED_WORDS):
        return "stressed"
    if any(word in lowered for word in HAPPY_WORDS):
        return "happy"
    return "neutral"


def emotion_prompt_block(state: dict, user_mood: str) -> str:
    return "\n".join(
        [
            "Current companion emotion state:",
            f"- energy: {state.get('energy', 70)}",
            f"- playfulness: {state.get('playfulness', 60)}",
            f"- focus: {state.get('focus', 80)}",
            f"- mood: {state.get('mood', 'calm')}",
            f"- detected_user_mood: {user_mood}",
            "- response_policy: emotion first, empathy second, conversation third, silence if needed",
            "- advice_policy: off by default",
        ]
    )


def _clamp(value: int) -> int:
    return max(0, min(100, value))


def _drift(value: int, target: int) -> int:
    if value < target:
        return value + 1
    if value > target:
        return value - 1
    return value
