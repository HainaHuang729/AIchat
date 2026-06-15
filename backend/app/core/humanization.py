from __future__ import annotations

import random

from app.core.companion_models import FavoritePhrase
from app.core.storage import read_json, write_json

PHRASES_FILE = "favorite_phrases.json"

DEFAULT_PHRASES = [
    FavoritePhrase(text="\u55ef\u2026\u2026", weight=1.0).to_dict(),
    FavoritePhrase(text="\u771f\u5047\u7684", weight=0.6).to_dict(),
    FavoritePhrase(text="\u6709\u610f\u601d", weight=0.7).to_dict(),
    FavoritePhrase(text="\u7b11\u6b7b", weight=0.4).to_dict(),
    FavoritePhrase(text="\u8ba9\u6211\u60f3\u60f3", weight=0.8).to_dict(),
    FavoritePhrase(text="\u6211\u5c31\u77e5\u9053", weight=0.45).to_dict(),
    FavoritePhrase(text="\u679c\u7136", weight=0.45).to_dict(),
]


def load_favorite_phrases() -> list[dict]:
    phrases = read_json(PHRASES_FILE, None)
    if not isinstance(phrases, list):
        phrases = DEFAULT_PHRASES
        write_json(PHRASES_FILE, phrases)
    return phrases


def choose_phrase(turn_count: int, playfulness: int, emotional_weight: float) -> str | None:
    probability = 0.08 if emotional_weight > 0.7 else 0.18 + max(0, playfulness - 50) / 500
    if random.random() > probability:
        return None

    available = []
    for phrase in load_favorite_phrases():
        last_used = int(phrase.get("last_used_turn", -999))
        cooldown = int(phrase.get("cooldown_turns", 6))
        if turn_count - last_used >= cooldown:
            available.append(phrase)

    if not available:
        return None

    weights = [float(item.get("weight", 1.0)) for item in available]
    selected = random.choices(available, weights=weights, k=1)[0]
    _mark_phrase_used(selected["text"], turn_count)
    return selected["text"]


def estimate_reply_delay_ms(reply_text: str, emotional_weight: float = 0.0) -> int:
    base_ms = 700
    per_char_ms = 12
    emotional_ms = int(450 * emotional_weight)
    delay = base_ms + len(reply_text) * per_char_ms + emotional_ms
    return max(700, min(4500, delay))


def humanization_directive(phrase: str | None, delay_ms: int) -> dict:
    return {
        "initial_delay_ms": delay_ms,
        "optional_phrase": phrase,
        "typing_animation": True,
        "natural_pacing": True,
    }


def _mark_phrase_used(text: str, turn_count: int) -> None:
    phrases = load_favorite_phrases()
    for phrase in phrases:
        if phrase.get("text") == text:
            phrase["last_used_turn"] = turn_count
            break
    write_json(PHRASES_FILE, phrases)
