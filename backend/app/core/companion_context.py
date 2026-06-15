from __future__ import annotations

from app.core.emotion_engine import detect_user_mood, emotion_prompt_block, update_emotion_state
from app.core.humanization import choose_phrase, humanization_directive
from app.core.memory_engine import add_turn, memory_prompt_block, retrieve_relevant_memories
from app.core.persona_engine import load_persona, persona_prompt_block
from app.core.prompt_builder import build_companion_system_prompt
from app.core.relationship_engine import relationship_prompt_block, update_relationship
from app.core.dataset_retriever import dataset_prompt_block, retrieve_dataset_context


def build_companion_context(user_text: str) -> dict:
    add_turn("user", user_text)
    persona = load_persona()
    relationship = update_relationship(user_text)
    emotion = update_emotion_state(user_text)
    user_mood = detect_user_mood(user_text)
    memories = retrieve_relevant_memories(user_text)
    dataset_context = retrieve_dataset_context(user_text)

    emotional_weight = 0.8 if user_mood in {"tired", "sad", "stressed"} else 0.2
    phrase = choose_phrase(
        turn_count=int(relationship.get("turn_count", 0)),
        playfulness=int(emotion.get("playfulness", 60)),
        emotional_weight=emotional_weight,
    )
    delay_ms = 900 + int(600 * emotional_weight)

    prompt = build_companion_system_prompt(
        persona_block=persona_prompt_block(persona),
        memory_block=memory_prompt_block(memories),
        relationship_block=relationship_prompt_block(relationship),
        emotion_block=emotion_prompt_block(emotion, user_mood),
        dataset_block=dataset_prompt_block(dataset_context),
        optional_phrase=phrase,
    )

    return {
        "system_prompt": prompt,
        "persona": persona,
        "relationship": relationship,
        "emotion": emotion,
        "relevant_memories": memories,
        "dataset_context": dataset_context,
        "humanization": humanization_directive(phrase, delay_ms),
    }
