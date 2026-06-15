from __future__ import annotations

from app.core.model_recommender import SWITCHABLE_MODELS
from app.core.storage import read_json, write_json

MODEL_STATE_FILE = "model_state.json"


def load_model_state(default_model: str) -> dict:
    state = read_json(MODEL_STATE_FILE, None)
    if not isinstance(state, dict):
        state = {"selected_model": default_model}
        write_json(MODEL_STATE_FILE, state)
    if state.get("selected_model") not in SWITCHABLE_MODELS:
        state["selected_model"] = default_model
        write_json(MODEL_STATE_FILE, state)
    return state


def select_model(model: str) -> dict:
    if model not in SWITCHABLE_MODELS:
        raise ValueError(f"Unsupported model: {model}")
    state = {"selected_model": model}
    write_json(MODEL_STATE_FILE, state)
    return state
