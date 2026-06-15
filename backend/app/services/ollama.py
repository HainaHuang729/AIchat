from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import urllib.error
import urllib.request

OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"


def is_ollama_installed() -> bool:
    return _ollama_executable() is not None


def is_ollama_running() -> bool:
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=3):
            return True
    except urllib.error.URLError:
        return False


def list_installed_models() -> list[str]:
    if not is_ollama_installed():
        return []
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            models = data.get("models", [])
            return [str(item.get("name") or item.get("model")) for item in models if item.get("name") or item.get("model")]
    except (urllib.error.URLError, json.JSONDecodeError):
        pass

    executable = _ollama_executable()
    if not executable:
        return []
    completed = subprocess.run(
        [executable, "list"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    if completed.returncode != 0:
        return []
    lines = completed.stdout.splitlines()[1:]
    models = []
    for line in lines:
        parts = line.split()
        if parts:
            models.append(parts[0])
    return models


def pull_model(model_name: str) -> subprocess.Popen[str]:
    executable = _ollama_executable()
    if not executable:
        raise RuntimeError("Ollama is not installed.")

    return subprocess.Popen(
        [executable, "pull", model_name],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def chat_once(model_name: str, system_prompt: str, user_text: str) -> str:
    no_think_user_text = f"{user_text}\n\n/no_think\n输出自然中文回复。不要输出思考过程。"
    payload = {
        "model": model_name,
        "stream": False,
        "think": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": no_think_user_text},
        ],
        "options": {
            "temperature": 0.75,
            "top_p": 0.9,
            "num_predict": 180,
        },
    }
    request = urllib.request.Request(
        OLLAMA_CHAT_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
    except TimeoutError as exc:
        raise RuntimeError("Ollama request timed out.") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Ollama is not running or the model is not available.") from exc

    message = data.get("message", {})
    content = message.get("content", "")
    content = str(content).strip()
    if content:
        return content

    retry_payload = {
        **payload,
        "messages": [
            {"role": "system", "content": "你是缪缪。像自然朋友一样用一句中文回复，不要输出思考过程。"},
            {"role": "user", "content": user_text},
        ],
        "options": {
            "temperature": 0.7,
            "top_p": 0.9,
            "num_predict": 80,
        },
    }
    retry_request = urllib.request.Request(
        OLLAMA_CHAT_URL,
        data=json.dumps(retry_payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(retry_request, timeout=120) as response:
        retry_data = json.loads(response.read().decode("utf-8"))
    retry_message = retry_data.get("message", {})
    return str(retry_message.get("content", "")).strip()


def _ollama_executable() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found

    candidates = [
        Path.home() / "AppData" / "Local" / "Programs" / "Ollama" / "ollama.exe",
        Path("C:/Program Files/Ollama/ollama.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None
