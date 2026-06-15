from __future__ import annotations

from app.core.companion_context import build_companion_context
from app.core.memory_engine import add_turn
from app.core.response_guard import clean_companion_reply
from app.services.ollama import chat_once


def create_companion_reply(user_text: str, model_name: str) -> dict:
    context = build_companion_context(user_text)
    raw_reply = chat_once(
        model_name=model_name,
        system_prompt=context["system_prompt"],
        user_text=user_text,
    )
    reply = clean_companion_reply(raw_reply, user_text)
    add_turn("companion", reply)

    return {
        "reply": reply,
        "model": model_name,
        "context": context,
    }
