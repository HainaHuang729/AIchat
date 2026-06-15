from __future__ import annotations

from app.core.companion_models import RelationshipState
from app.core.storage import read_json, write_json

RELATIONSHIP_FILE = "relationship.json"

LEVEL_NAMES = {
    0: "stranger",
    1: "acquainted",
    2: "familiar",
    3: "good_friend",
    4: "very_close",
}


def load_relationship() -> dict:
    relationship = read_json(RELATIONSHIP_FILE, None)
    if not isinstance(relationship, dict):
        relationship = RelationshipState().to_dict()
        write_json(RELATIONSHIP_FILE, relationship)
    relationship.setdefault("days_since_last_seen", 0)
    return relationship


def update_relationship(user_text: str) -> dict:
    relationship = load_relationship()
    relationship["turn_count"] = int(relationship.get("turn_count", 0)) + 1
    if _is_emotional(user_text):
        relationship["emotional_moments"] = int(relationship.get("emotional_moments", 0)) + 1

    relationship["level"] = _calculate_level(
        relationship["turn_count"],
        int(relationship.get("conversation_days", 0)),
        relationship["emotional_moments"],
    )
    write_json(RELATIONSHIP_FILE, relationship)
    return relationship


def relationship_prompt_block(relationship: dict) -> str:
    level = int(relationship.get("level", 0))
    days_absent = int(relationship.get("days_since_last_seen", 0))
    return "\n".join(
        [
            "Relationship state:",
            f"- level: {level} ({LEVEL_NAMES.get(level, 'unknown')})",
            "- positioning: longtime soul friend, not lover, sibling, support agent, or mentor",
            f"- address_style: {address_style(level, relationship.get('nickname', ''))}",
            f"- initiative: {initiative_style(level)}",
            f"- absence_greeting: {absence_greeting_policy(days_absent)}",
            f"- turn_count: {relationship.get('turn_count', 0)}",
            f"- emotional_moments: {relationship.get('emotional_moments', 0)}",
        ]
    )


def address_style(level: int, nickname: str = "") -> str:
    if nickname and level >= 2:
        return nickname
    if level >= 4:
        return "very familiar, warm callbacks are allowed"
    if level >= 2:
        return "casual and friendly"
    return "warm but not overly intimate"


def initiative_style(level: int) -> str:
    if level >= 4:
        return "can notice changes and say you missed the user, without guilt or demands"
    if level >= 3:
        return "moderate, one gentle check-in at a time"
    if level >= 1:
        return "light, no pressure to reply"
    return "low, let the user set pace"


def absence_greeting_policy(days_absent: int) -> str:
    if days_absent >= 3:
        return "\u7ec8\u4e8e\u6765\u4e86 / \u6211\u8fd8\u4ee5\u4e3a\u4f60\u5931\u8e2a\u4e86 / \u6700\u8fd1\u600e\u4e48\u6837"
    return "no absence greeting needed"


def _calculate_level(turns: int, days: int, emotional_moments: int) -> int:
    score = turns * 0.04 + days * 0.6 + emotional_moments * 0.8
    if score >= 16:
        return 4
    if score >= 9:
        return 3
    if score >= 4:
        return 2
    if score >= 1:
        return 1
    return 0


def _is_emotional(text: str) -> bool:
    signals = [
        "tired",
        "sad",
        "lonely",
        "angry",
        "\u7d2f",
        "\u96be\u8fc7",
        "\u5b64\u72ec",
        "\u751f\u6c14",
        "\u5d29\u6e83",
        "\u538b\u529b",
        "\u5f00\u5fc3",
        "\u4ec0\u4e48\u90fd\u4e0d\u60f3\u505a",
    ]
    lowered = text.lower()
    return any(signal in lowered for signal in signals)
