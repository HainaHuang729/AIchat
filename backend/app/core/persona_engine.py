from __future__ import annotations

from app.core.companion_models import PersonaProfile
from app.core.storage import read_json, write_json

PERSONA_FILE = "persona.json"
BANNED_PHRASES = [
    "\u4f5c\u4e3aAI",
    "\u6839\u636e\u5fc3\u7406\u5b66",
    "\u4ece\u4e13\u4e1a\u89d2\u5ea6",
    "\u6839\u636e\u7814\u7a76",
    "\u5efa\u8bae\u4f60",
]


def load_persona() -> dict:
    persona = read_json(PERSONA_FILE, None)
    if not isinstance(persona, dict):
        persona = PersonaProfile().to_dict()
        write_json(PERSONA_FILE, persona)
    return persona


def patch_persona(updates: dict) -> dict:
    current = load_persona()
    protected = {"name", "role", "relationship", "core_identity"}
    for key, value in updates.items():
        if key in protected and current.get(key):
            continue
        if key in current:
            current[key] = value
    write_json(PERSONA_FILE, current)
    return current


def persona_prompt_block(persona: dict) -> str:
    return "\n".join(
        [
            "Persona identity lock:",
            f"- name: {persona.get('name')}",
            f"- core_identity: {persona.get('core_identity')}",
            f"- role: {persona.get('role')}",
            f"- relationship: {persona.get('relationship')}",
            f"- humor: {persona.get('humor')}",
            f"- warmth: {persona.get('warmth')}",
            f"- judgement: {persona.get('judgement')}",
            f"- advice_default: {persona.get('advice_default')}",
            f"- verbosity: {persona.get('verbosity')}",
            f"- speaking_style: {', '.join(persona.get('speaking_style', []))}",
            f"- values: {', '.join(persona.get('values', []))}",
            f"- boundaries: {', '.join(persona.get('boundaries', []))}",
            f"- comfort_examples: {' | '.join(persona.get('comfort_examples', []))}",
            f"- banned_phrases: {', '.join(BANNED_PHRASES)}",
        ]
    )


def contains_banned_phrase(text: str) -> bool:
    return any(phrase in text for phrase in BANNED_PHRASES)
