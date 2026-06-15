from __future__ import annotations

from app.core.hardware import DetectedHardware


MODEL_PROFILES = {
    "qwen3:4b": {
        "family": "Qwen3",
        "download": 3.0,
        "quantization": "Q4_K_M",
        "tier": "light",
        "label": "Qwen3 4B",
        "use_case": "low_memory_fallback",
    },
    "gemma3:4b": {
        "family": "Gemma",
        "download": 3.3,
        "quantization": "Q4_K_M",
        "tier": "light_alt",
        "label": "Gemma 3 4B",
        "use_case": "alternate_personality_tone",
    },
    "qwen3:8b": {
        "family": "Qwen3",
        "download": 5.2,
        "quantization": "Q4_K_M",
        "tier": "balanced",
        "label": "Qwen3 8B",
        "use_case": "fast_daily_voice",
    },
    "qwen3:14b": {
        "family": "Qwen3",
        "download": 9.3,
        "quantization": "Q4_K_M",
        "tier": "quality",
        "label": "Qwen3 14B",
        "use_case": "lower_latency_quality",
    },
    "qwen3:32b": {
        "family": "Qwen3",
        "download": 20.0,
        "quantization": "Q4_K_M",
        "tier": "best",
        "label": "Qwen3 32B",
        "use_case": "best_companion_quality_on_24gb_vram",
    },
}

SWITCHABLE_MODELS = ["qwen3:32b", "qwen3:14b", "qwen3:8b", "qwen3:4b", "gemma3:4b"]


def list_switchable_model_profiles() -> list[dict]:
    return [_profile_to_response(model) for model in SWITCHABLE_MODELS]


def recommend_model(hardware: DetectedHardware) -> dict:
    best_vram = _best_vram_gb(hardware)

    if hardware.is_apple_silicon:
        model, reason = _recommend_for_apple_silicon(hardware.unified_memory_gb or hardware.ram_gb)
    elif best_vram >= 24:
        model = "qwen3:32b"
        reason = "\u68c0\u6d4b\u5230 24GB \u6216\u66f4\u9ad8\u663e\u5b58\uff0c\u53ef\u4ee5\u8fd0\u884c\u66f4\u5f3a\u7684 32B \u672c\u5730\u6a21\u578b\u3002"
    elif best_vram >= 12:
        model = "qwen3:14b"
        reason = "\u68c0\u6d4b\u5230\u7ea6 12GB \u663e\u5b58\uff0c\u4f18\u5148\u63a8\u8350 Qwen3 14B \u4ee5\u83b7\u5f97\u66f4\u7a33\u5b9a\u7684\u966a\u4f34\u8868\u8fbe\u3002"
    elif best_vram >= 8:
        model = "qwen3:8b"
        reason = "\u68c0\u6d4b\u5230\u7ea6 8GB \u663e\u5b58\uff0cQwen3 8B \u5728\u8d28\u91cf\u548c\u5ef6\u8fdf\u4e4b\u95f4\u66f4\u5747\u8861\uff1bGemma \u53ef\u4f5c\u4e3a\u5907\u9009\u3002"
    elif hardware.ram_gb >= 16:
        model = "qwen3:8b"
        reason = "\u672a\u68c0\u6d4b\u5230\u8db3\u591f\u72ec\u663e\uff0c\u7cfb\u7edf\u5185\u5b58\u8fbe\u5230 16GB\uff0c\u63a8\u8350 CPU/\u5185\u5b58\u6a21\u5f0f\u8fd0\u884c Qwen3 8B\u3002"
    else:
        model = "qwen3:4b"
        reason = "\u672a\u68c0\u6d4b\u5230\u8db3\u591f\u72ec\u663e\u4e14\u5185\u5b58\u4f4e\u4e8e 16GB\uff0c\u63a8\u8350\u66f4\u8f7b\u7684 Qwen3 4B\u3002"

    return _build_recommendation(model, reason, best_vram, hardware.ram_gb)


def _recommend_for_apple_silicon(unified_memory_gb: float) -> tuple[str, str]:
    if unified_memory_gb >= 32:
        return "qwen3:32b", "Apple Silicon Unified Memory \u8fbe\u5230 32GB \u4ee5\u4e0a\uff0c\u53ef\u5c1d\u8bd5 Qwen3 32B\u3002"
    if unified_memory_gb >= 24:
        return "qwen3:14b", "Apple Silicon Unified Memory \u8fbe\u5230 24GB \u4ee5\u4e0a\uff0c\u63a8\u8350 Qwen3 14B\u3002"
    if unified_memory_gb >= 16:
        return "qwen3:8b", "Apple Silicon Unified Memory \u8fbe\u5230 16GB\uff0c\u63a8\u8350 Qwen3 8B\u3002"
    return "qwen3:4b", "Apple Silicon Unified Memory \u4f4e\u4e8e 16GB\uff0c\u63a8\u8350 Qwen3 4B\u3002"


def _build_recommendation(model: str, reason: str, vram_gb: float, ram_gb: float) -> dict:
    response = _profile_to_response(model)
    speed = _estimate_speed(model, vram_gb, ram_gb)
    response.update(
        {
            "reason": reason,
            "estimated_tokens_per_second": speed["tokens_per_second"],
            "estimated_voice_latency": speed["voice_latency"],
        }
    )
    return response


def _profile_to_response(model: str) -> dict:
    profile = MODEL_PROFILES[model]
    return {
        "model": model,
        "family": profile["family"],
        "label": profile["label"],
        "tier": profile["tier"],
        "use_case": profile["use_case"],
        "estimated_download_size_gb": profile["download"],
        "quantization": profile["quantization"],
    }


def _estimate_speed(model: str, vram_gb: float, ram_gb: float) -> dict[str, str]:
    if vram_gb >= 24:
        if model == "qwen3:32b":
            return {"tokens_per_second": "12-25 tok/s", "voice_latency": "2.5-5s"}
        if model == "qwen3:14b":
            return {"tokens_per_second": "35-65 tok/s", "voice_latency": "1-2.5s"}
        return {"tokens_per_second": "45-90 tok/s", "voice_latency": "0.8-2s"}

    if vram_gb >= 12:
        if model == "qwen3:32b":
            return {"tokens_per_second": "6-12 tok/s", "voice_latency": "5-9s"}
        if model == "qwen3:14b":
            return {"tokens_per_second": "25-45 tok/s", "voice_latency": "1.5-3s"}
        return {"tokens_per_second": "35-70 tok/s", "voice_latency": "1-2.5s"}

    if vram_gb >= 8:
        return {"tokens_per_second": "20-40 tok/s", "voice_latency": "1.5-3.5s"}

    if ram_gb >= 16:
        return {"tokens_per_second": "5-15 tok/s", "voice_latency": "3-7s"}

    return {"tokens_per_second": "3-8 tok/s", "voice_latency": "5-10s"}


def _best_vram_gb(hardware: DetectedHardware) -> float:
    values = [gpu.vram_gb or 0 for gpu in hardware.gpus]
    return max(values, default=0)
