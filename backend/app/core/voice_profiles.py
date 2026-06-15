from __future__ import annotations

from pathlib import Path

from app.core.storage import read_json, write_json
from app.core.storage import DATA_DIR

VOICE_PROFILES_FILE = "voice_profiles.json"

DEFAULT_VOICE_PROFILES = {
    "selected_voice": "default_zh_huayan",
    "voices": [
        {
            "id": "default_zh_huayan",
            "label": "Huayan Chinese",
            "description": "Default local Piper Chinese voice.",
            "engine": "piper",
            "model_path": "backend/models/piper/voice.onnx",
            "config_path": "backend/models/piper/voice.onnx.json",
            "style": {
                "warmth": 0.75,
                "speed": "normal",
                "tone": "neutral_warm",
            },
        },
        {
            "id": "custom_muerseus",
            "label": "Muerseus style",
            "description": "Authorized/custom Piper voice slot. Put model files in backend/models/piper/muerseus.",
            "engine": "piper",
            "model_path": "backend/models/piper/muerseus/voice.onnx",
            "config_path": "backend/models/piper/muerseus/voice.onnx.json",
            "style": {
                "warmth": 0.85,
                "speed": "slightly_slow",
                "tone": "soft_low",
            },
        },
    ],
}


def load_voice_profiles() -> dict:
    profiles = read_json(VOICE_PROFILES_FILE, None)
    if not isinstance(profiles, dict):
        profiles = DEFAULT_VOICE_PROFILES
        write_json(VOICE_PROFILES_FILE, profiles)
    profiles.setdefault("selected_voice", "default_zh_huayan")
    profiles.setdefault("voices", [])
    return profiles


def list_voice_profiles() -> dict:
    profiles = load_voice_profiles()
    selected = profiles.get("selected_voice")
    voices = []
    for voice in profiles.get("voices", []):
        voice = dict(voice)
        voice["selected"] = voice.get("id") == selected
        voice["available"] = _voice_files_available(voice)
        voices.append(voice)
    return {"selected_voice": selected, "voices": voices}


def select_voice_profile(voice_id: str) -> dict:
    profiles = load_voice_profiles()
    voice = _find_voice(profiles, voice_id)
    if not voice:
        raise ValueError(f"Unknown voice profile: {voice_id}")
    if not _voice_files_available(voice):
        raise ValueError(f"Voice profile is missing model files: {voice_id}")
    profiles["selected_voice"] = voice_id
    write_json(VOICE_PROFILES_FILE, profiles)
    return profiles


def selected_voice_profile() -> dict | None:
    profiles = load_voice_profiles()
    voice = _find_voice(profiles, profiles.get("selected_voice"))
    if voice and _voice_files_available(voice):
        return voice
    fallback = _find_voice(profiles, "default_zh_huayan")
    if fallback and _voice_files_available(fallback):
        profiles["selected_voice"] = fallback["id"]
        write_json(VOICE_PROFILES_FILE, profiles)
        return fallback
    return None


def _find_voice(profiles: dict, voice_id: str | None) -> dict | None:
    for voice in profiles.get("voices", []):
        if voice.get("id") == voice_id:
            return voice
    return None


def _voice_files_available(voice: dict) -> bool:
    model = voice.get("model_path")
    config = voice.get("config_path")
    return bool(
        model
        and config
        and _resolve_project_path(model).exists()
        and _resolve_project_path(config).exists()
    )


def _resolve_project_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    workspace_root = DATA_DIR.parents[1]
    return workspace_root / path
