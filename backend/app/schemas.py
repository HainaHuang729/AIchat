from pydantic import BaseModel, Field


class GpuInfo(BaseModel):
    name: str
    vram_gb: float | None = None
    vendor: str | None = None


class HardwareInfo(BaseModel):
    cpu: str
    ram_gb: float
    gpus: list[GpuInfo] = Field(default_factory=list)
    disk_free_gb: float
    os: str
    is_apple_silicon: bool = False
    unified_memory_gb: float | None = None


class ModelRecommendation(BaseModel):
    model: str
    family: str
    label: str | None = None
    tier: str | None = None
    use_case: str | None = None
    reason: str
    estimated_download_size_gb: float
    estimated_tokens_per_second: str
    estimated_voice_latency: str
    quantization: str


class StartupStatus(BaseModel):
    hardware: HardwareInfo
    recommendation: ModelRecommendation


class CompanionContextRequest(BaseModel):
    user_text: str = Field(min_length=1, max_length=4000)


class HumanizationDirective(BaseModel):
    initial_delay_ms: int
    optional_phrase: str | None = None
    typing_animation: bool
    natural_pacing: bool


class CompanionContextResponse(BaseModel):
    system_prompt: str
    persona: dict
    relationship: dict
    emotion: dict
    relevant_memories: list[dict]
    dataset_context: dict = Field(default_factory=dict)
    humanization: HumanizationDirective


class CompanionRetrievalResponse(BaseModel):
    text: str
    dataset_context: dict


class EndSessionMemoryRequest(BaseModel):
    today_mood: str = Field(default="", max_length=200)
    pressure_sources: list[str] = Field(default_factory=list, max_length=12)
    happy_moments: list[str] = Field(default_factory=list, max_length=12)
    repeated_topics: list[str] = Field(default_factory=list, max_length=12)
    importance: float = Field(default=0.7, ge=0, le=1)


class EndSessionMemoryResponse(BaseModel):
    memory: dict


class CompanionChatRequest(BaseModel):
    user_text: str = Field(min_length=1, max_length=4000)
    model: str | None = None


class CompanionChatResponse(BaseModel):
    reply: str
    model: str
    context: CompanionContextResponse


class ModelCatalogItem(BaseModel):
    model: str
    family: str
    label: str
    tier: str
    use_case: str
    estimated_download_size_gb: float
    quantization: str
    installed: bool = False
    selected: bool = False


class ModelCatalogResponse(BaseModel):
    recommended_model: str
    selected_model: str
    ollama_installed: bool
    ollama_running: bool
    models: list[ModelCatalogItem]


class SelectModelRequest(BaseModel):
    model: str


class SelectModelResponse(BaseModel):
    selected_model: str


class PullModelResponse(BaseModel):
    model: str
    started: bool
    message: str


class VoiceStatusResponse(BaseModel):
    stt: dict
    tts: dict


class VoiceChatResponse(BaseModel):
    user_text: str
    reply: str
    model: str
    audio_base64: str
    audio_mime: str
    context: CompanionContextResponse


class VoiceProfileResponse(BaseModel):
    selected_voice: str
    voices: list[dict]


class SelectVoiceRequest(BaseModel):
    voice_id: str


class SelectVoiceResponse(BaseModel):
    selected_voice: str
