from __future__ import annotations

import base64
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import uuid

from app.services.companion_chat import create_companion_reply
from app.core.storage import DATA_DIR
from app.core.voice_profiles import list_voice_profiles, selected_voice_profile

_WHISPER_MODEL = None


def get_voice_status() -> dict:
    piper_exe = _piper_executable()
    piper_model = _piper_model_path()
    voices = list_voice_profiles()
    return {
        "stt": {
            "engine": "faster-whisper",
            "available": importlib.util.find_spec("faster_whisper") is not None,
            "model": os.environ.get("WHISPER_MODEL", "small"),
        },
        "tts": {
            "engine": "piper" if piper_exe and piper_model else "windows_sapi",
            "piper_available": bool(piper_exe),
            "piper_model_configured": bool(piper_model),
            "windows_sapi_fallback": _is_windows(),
            "selected_voice": voices.get("selected_voice"),
            "voices": voices.get("voices", []),
        },
    }


def create_voice_reply(audio_path: Path, model_name: str) -> dict:
    user_text = transcribe_audio(audio_path)
    chat = create_companion_reply(user_text, model_name)
    audio_bytes = synthesize_speech(chat["reply"])
    return {
        "user_text": user_text,
        "reply": chat["reply"],
        "model": chat["model"],
        "audio_base64": base64.b64encode(audio_bytes).decode("ascii"),
        "audio_mime": "audio/wav",
        "context": chat["context"],
    }


def transcribe_audio(audio_path: Path) -> str:
    if importlib.util.find_spec("faster_whisper") is None:
        raise RuntimeError("faster-whisper is not installed.")

    from faster_whisper import WhisperModel

    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        model_size = os.environ.get("WHISPER_MODEL", "small")
        device = os.environ.get("WHISPER_DEVICE", "cpu")
        compute_type = os.environ.get("WHISPER_COMPUTE_TYPE", "float16" if device == "cuda" else "int8")
        default_download_root = str(Path.home() / ".local_ai_companion" / "models" / "whisper")
        download_root = os.environ.get("WHISPER_DOWNLOAD_ROOT", default_download_root)
        Path(download_root).mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("HF_HOME", str(Path(download_root).parent / "hf_home"))
        model_path = _local_whisper_snapshot(model_size, Path(download_root)) or model_size
        try:
            _WHISPER_MODEL = WhisperModel(
                model_path,
                device=device,
                compute_type=compute_type,
                download_root=download_root,
            )
        except RuntimeError:
            _WHISPER_MODEL = WhisperModel(
                model_path,
                device="cpu",
                compute_type="int8",
                download_root=download_root,
            )

    segments, _info = _WHISPER_MODEL.transcribe(str(audio_path), vad_filter=True)
    text = "".join(segment.text for segment in segments).strip()
    if not text:
        raise RuntimeError("No speech was detected.")
    return text


def synthesize_speech(text: str) -> bytes:
    piper_exe = _piper_executable()
    piper_model = _piper_model_path()
    if piper_exe and piper_model:
        return _synthesize_with_piper(text, piper_exe, piper_model)
    if _is_windows():
        return _synthesize_with_windows_sapi(text)
    raise RuntimeError("No local TTS engine is available.")


def _synthesize_with_piper(text: str, piper_exe: str, piper_model: str) -> bytes:
    work_dir = _voice_work_dir()
    output_path = work_dir / f"{uuid.uuid4().hex}_reply.wav"
    try:
        completed = subprocess.run(
            [
                _ascii_workspace_path(Path(piper_exe)),
                "--model",
                _ascii_workspace_path(Path(piper_model)),
                "--output_file",
                _ascii_workspace_path(output_path),
            ],
            input=text,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )
        if completed.returncode != 0 or not output_path.exists():
            raise RuntimeError("Piper failed to synthesize speech.")
        return output_path.read_bytes()
    finally:
        _safe_unlink(output_path)


def _synthesize_with_windows_sapi(text: str) -> bytes:
    work_dir = _voice_work_dir()
    stem = uuid.uuid4().hex
    text_path = work_dir / f"{stem}_reply.txt"
    output_path = work_dir / f"{stem}_reply.wav"
    try:
        text_path.write_text(text, encoding="utf-8")
        env = os.environ.copy()
        env["VOICE_TEXT_PATH"] = str(text_path)
        env["VOICE_OUTPUT_PATH"] = str(output_path)
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$synth.Rate = 0; "
            "$synth.Volume = 95; "
            "$synth.SetOutputToWaveFile($env:VOICE_OUTPUT_PATH); "
            "$synth.Speak([IO.File]::ReadAllText($env:VOICE_TEXT_PATH, [Text.Encoding]::UTF8)); "
            "$synth.Dispose();"
        )
        completed = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
            env=env,
        )
        if completed.returncode != 0 or not output_path.exists() or output_path.stat().st_size < 128:
            raise RuntimeError("Windows SAPI failed to synthesize speech.")
        return output_path.read_bytes()
    finally:
        _safe_unlink(text_path)
        _safe_unlink(output_path)


def _piper_executable() -> str | None:
    configured = os.environ.get("PIPER_EXE")
    if configured and Path(configured).exists():
        return configured
    found = shutil.which("piper")
    if found:
        return found
    candidates = [
        Path("P:/backend/vendor/piper/piper/piper.exe"),
        Path("backend") / "vendor" / "piper" / "piper" / "piper.exe",
        Path("vendor") / "piper" / "piper" / "piper.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def _piper_model_path() -> str | None:
    configured = os.environ.get("PIPER_VOICE_MODEL")
    if configured and Path(configured).exists():
        return configured
    selected = selected_voice_profile()
    if selected:
        model_path = selected.get("model_path")
        if model_path and Path(model_path).exists():
            return model_path
    mapped = Path("P:/backend/models/piper/voice.onnx")
    if mapped.exists():
        return str(mapped)
    default = Path("backend") / "models" / "piper" / "voice.onnx"
    if default.exists():
        return str(default)
    return None


def _is_windows() -> bool:
    return os.name == "nt"


def _voice_work_dir() -> Path:
    work_dir = DATA_DIR / "voice_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    return work_dir


def _ascii_workspace_path(path: Path) -> str:
    absolute = path.resolve()
    workspace_root = DATA_DIR.parents[1].resolve()
    if _is_ascii(str(absolute)):
        return str(absolute)
    mapped_root = _ensure_ascii_drive(workspace_root)
    if mapped_root:
        try:
            return str(mapped_root / absolute.relative_to(workspace_root))
        except ValueError:
            return str(absolute)
    return str(absolute)


def _ensure_ascii_drive(workspace_root: Path) -> Path | None:
    if not _is_windows():
        return None
    mapped_root = Path("P:/")
    if (mapped_root / "backend").exists():
        return mapped_root
    completed = subprocess.run(
        ["cmd", "/c", "subst", "P:", str(workspace_root)],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=5,
    )
    if completed.returncode == 0 and (mapped_root / "backend").exists():
        return mapped_root
    return None


def _is_ascii(text: str) -> bool:
    try:
        text.encode("ascii")
    except UnicodeEncodeError:
        return False
    return True


def _safe_unlink(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def _local_whisper_snapshot(model_size: str, download_root: Path) -> str | None:
    repo_dir = download_root / f"models--Systran--faster-whisper-{model_size}"
    snapshots_dir = repo_dir / "snapshots"
    if not snapshots_dir.exists():
        return None
    candidates = [path.parent for path in snapshots_dir.rglob("model.bin")]
    if not candidates:
        return None
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return str(candidates[0])
