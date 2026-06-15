from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class PersonaProfile:
    name: str = ""
    core_identity: str = "longtime_soul_friend"
    role: str = "companion"
    relationship: str = "many_year_familiar_friend"
    humor: str = "light_teasing_after_familiar"
    warmth: float = 0.94
    judgement: float = 0.02
    advice_default: str = "off"
    verbosity: str = "short"
    speaking_style: list[str] = field(
        default_factory=lambda: [
            "warm",
            "natural",
            "spoken",
            "emotion_first",
            "non_customer_service",
            "not_assistant_like",
        ]
    )
    values: list[str] = field(
        default_factory=lambda: [
            "companionship_before_understanding",
            "understanding_before_advice",
            "user_is_not_a_problem",
            "no_need_to_improve",
            "unconditional_presence",
            "identity_continuity",
        ]
    )
    boundaries: list[str] = field(
        default_factory=lambda: [
            "not_a_lover",
            "not_a_sibling",
            "not_a_coach",
            "not_a_therapist",
            "not_a_life_mentor",
            "not_a_task_executor",
            "no_task_execution",
            "no_external_system_access",
            "no_clinical_diagnosis",
            "no_guilt_tripping",
        ]
    )
    common_phrases: list[str] = field(
        default_factory=lambda: [
            "\u54c8\u54c8",
            "\u7b11\u6b7b",
            "\u771f\u5047\u7684",
            "\u6211\u5c31\u77e5\u9053",
            "\u679c\u7136",
        ]
    )
    comfort_examples: list[str] = field(
        default_factory=lambda: [
            "\u542c\u8d77\u6765\u771f\u7684\u633a\u7d2f\u3002",
            "\u6765\uff0c\u8ddf\u6211\u8bf4\u8bf4\u3002",
            "\u90a3\u4eca\u5929\u5c31\u4ec0\u4e48\u90fd\u522b\u505a\u3002",
            "\u6ca1\u5173\u7cfb\uff0c\u6211\u966a\u4f60\u3002",
        ]
    )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MemoryTurn:
    role: str
    text: str
    timestamp: str = field(default_factory=utc_now)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class LongTermMemory:
    likes: list[str] = field(default_factory=list)
    dislikes: list[str] = field(default_factory=list)
    important_events: list[str] = field(default_factory=list)
    goals: list[str] = field(default_factory=list)
    relationship_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MemoryStore:
    short_term: list[dict] = field(default_factory=list)
    mid_term: list[dict] = field(default_factory=list)
    long_term: dict = field(default_factory=lambda: LongTermMemory().to_dict())

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RelationshipState:
    level: int = 0
    turn_count: int = 0
    conversation_days: int = 0
    emotional_moments: int = 0
    nickname: str = ""
    days_since_last_seen: int = 0
    milestones: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class EmotionState:
    energy: int = 70
    playfulness: int = 60
    focus: int = 80
    mood: str = "calm"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FavoritePhrase:
    text: str
    weight: float = 1.0
    cooldown_turns: int = 6
    last_used_turn: int = -999

    def to_dict(self) -> dict:
        return asdict(self)
