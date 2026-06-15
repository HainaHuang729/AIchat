from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Persona:
    role: str = "old_friend"
    style: str = "warm"
    humor: float = 0.7
    caring: float = 0.9
    proactive: float = 0.6

    def to_dict(self) -> dict:
        return asdict(self)
