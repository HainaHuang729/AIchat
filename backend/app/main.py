from pathlib import Path
import uuid

from fastapi import FastAPI
from fastapi import File
from fastapi import Form
from fastapi import HTTPException
from fastapi import Query
from fastapi import UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.core.companion_context import build_companion_context
from app.core.dataset_retriever import retrieve_dataset_context
from app.core.hardware import detect_hardware
from app.core.memory_engine import add_emotional_session_summary
from app.core.model_recommender import list_switchable_model_profiles
from app.core.model_recommender import recommend_model
from app.core.model_state import load_model_state, select_model
from app.core.storage import DATA_DIR
from app.core.voice_profiles import list_voice_profiles, select_voice_profile
from app.schemas import (
    CompanionChatRequest,
    CompanionChatResponse,
    CompanionContextRequest,
    CompanionContextResponse,
    CompanionRetrievalResponse,
    EndSessionMemoryRequest,
    EndSessionMemoryResponse,
    GpuInfo,
    HardwareInfo,
    ModelRecommendation,
    ModelCatalogResponse,
    PullModelResponse,
    SelectModelRequest,
    SelectModelResponse,
    StartupStatus,
    VoiceChatResponse,
    VoiceProfileResponse,
    SelectVoiceRequest,
    SelectVoiceResponse,
    VoiceStatusResponse,
)
from app.services.companion_chat import create_companion_reply
from app.services.ollama import is_ollama_installed, is_ollama_running, list_installed_models, pull_model
from app.services.voice import create_voice_reply, get_voice_status

app = FastAPI(title="Local Companion AI", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3011",
        "http://127.0.0.1:3011",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/hardware", response_model=HardwareInfo)
def get_hardware() -> HardwareInfo:
    hardware = detect_hardware()
    return _hardware_to_schema(hardware)


@app.get("/api/recommendation", response_model=ModelRecommendation)
def get_recommendation() -> ModelRecommendation:
    hardware = detect_hardware()
    return ModelRecommendation(**recommend_model(hardware))


@app.get("/api/startup", response_model=StartupStatus)
def get_startup_status() -> StartupStatus:
    hardware = detect_hardware()
    return StartupStatus(
        hardware=_hardware_to_schema(hardware),
        recommendation=ModelRecommendation(**recommend_model(hardware)),
    )


@app.post("/api/companion/context", response_model=CompanionContextResponse)
def create_companion_context(request: CompanionContextRequest) -> CompanionContextResponse:
    return CompanionContextResponse(**build_companion_context(request.user_text))


@app.get("/api/companion/retrieval", response_model=CompanionRetrievalResponse)
def companion_retrieval(text: str = Query(min_length=1, max_length=4000)) -> CompanionRetrievalResponse:
    return CompanionRetrievalResponse(
        text=text,
        dataset_context=retrieve_dataset_context(text),
    )


@app.post("/api/companion/session/end", response_model=EndSessionMemoryResponse)
def end_companion_session(request: EndSessionMemoryRequest) -> EndSessionMemoryResponse:
    memory = add_emotional_session_summary(
        today_mood=request.today_mood,
        pressure_sources=request.pressure_sources,
        happy_moments=request.happy_moments,
        repeated_topics=request.repeated_topics,
        importance=request.importance,
    )
    return EndSessionMemoryResponse(memory=memory)


@app.post("/api/companion/chat", response_model=CompanionChatResponse)
def companion_chat(request: CompanionChatRequest) -> CompanionChatResponse:
    model_name = request.model
    if not model_name:
        hardware = detect_hardware()
        recommended = recommend_model(hardware)["model"]
        model_name = load_model_state(recommended)["selected_model"]

    if not is_ollama_installed():
        raise HTTPException(
            status_code=503,
            detail={"code": "ollama_not_installed", "message": "Ollama is not installed."},
        )
    if not is_ollama_running():
        raise HTTPException(
            status_code=503,
            detail={"code": "ollama_not_running", "message": "Ollama is not running."},
        )
    if model_name not in set(list_installed_models()):
        raise HTTPException(
            status_code=409,
            detail={"code": "model_not_installed", "message": f"Model is not installed: {model_name}"},
        )

    try:
        result = create_companion_reply(request.user_text, model_name)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "model_request_failed", "message": str(exc)},
        ) from exc

    return CompanionChatResponse(**result)


@app.get("/api/models", response_model=ModelCatalogResponse)
def get_models() -> ModelCatalogResponse:
    hardware = detect_hardware()
    recommended = recommend_model(hardware)["model"]
    selected = load_model_state(recommended)["selected_model"]
    installed = set(list_installed_models())
    models = []
    for profile in list_switchable_model_profiles():
        model_name = profile["model"]
        models.append(
            {
                **profile,
                "installed": model_name in installed,
                "selected": model_name == selected,
            }
        )

    return ModelCatalogResponse(
        recommended_model=recommended,
        selected_model=selected,
        ollama_installed=is_ollama_installed(),
        ollama_running=is_ollama_running(),
        models=models,
    )


@app.post("/api/models/select", response_model=SelectModelResponse)
def select_companion_model(request: SelectModelRequest) -> SelectModelResponse:
    try:
        state = select_model(request.model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SelectModelResponse(selected_model=state["selected_model"])


@app.post("/api/models/{model_name:path}/pull", response_model=PullModelResponse)
def pull_companion_model(model_name: str) -> PullModelResponse:
    try:
        pull_model(model_name)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return PullModelResponse(
        model=model_name,
        started=True,
        message="Download started in Ollama.",
    )


@app.get("/api/voice/status", response_model=VoiceStatusResponse)
def voice_status() -> VoiceStatusResponse:
    return VoiceStatusResponse(**get_voice_status())


@app.get("/api/voice/profiles", response_model=VoiceProfileResponse)
def voice_profiles() -> VoiceProfileResponse:
    return VoiceProfileResponse(**list_voice_profiles())


@app.post("/api/voice/profiles/select", response_model=SelectVoiceResponse)
def select_voice(request: SelectVoiceRequest) -> SelectVoiceResponse:
    try:
        profiles = select_voice_profile(request.voice_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SelectVoiceResponse(selected_voice=profiles["selected_voice"])


@app.post("/api/voice/chat", response_model=VoiceChatResponse)
async def voice_chat(
    audio: UploadFile = File(...),
    model: str | None = Form(default=None),
) -> VoiceChatResponse:
    hardware = detect_hardware()
    recommended = recommend_model(hardware)["model"]
    model_name = model or load_model_state(recommended)["selected_model"]

    suffix = Path(audio.filename or "audio.webm").suffix or ".webm"
    voice_work = DATA_DIR / "voice_work"
    voice_work.mkdir(parents=True, exist_ok=True)
    audio_path = voice_work / f"{uuid.uuid4().hex}_input{suffix}"
    try:
        audio_path.write_bytes(await audio.read())
        result = create_voice_reply(audio_path, model_name)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        try:
            if audio_path.exists():
                audio_path.unlink()
        except OSError:
            pass

    return VoiceChatResponse(**result)


def _hardware_to_schema(hardware) -> HardwareInfo:
    return HardwareInfo(
        cpu=hardware.cpu,
        ram_gb=hardware.ram_gb,
        gpus=[
            GpuInfo(name=gpu.name, vram_gb=gpu.vram_gb, vendor=gpu.vendor)
            for gpu in hardware.gpus
        ],
        disk_free_gb=hardware.disk_free_gb,
        os=hardware.os,
        is_apple_silicon=hardware.is_apple_silicon,
        unified_memory_gb=hardware.unified_memory_gb,
    )
