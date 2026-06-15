export type GpuInfo = {
  name: string;
  vram_gb: number | null;
  vendor: string | null;
};

export type HardwareInfo = {
  cpu: string;
  ram_gb: number;
  gpus: GpuInfo[];
  disk_free_gb: number;
  os: string;
  is_apple_silicon: boolean;
  unified_memory_gb: number | null;
};

export type ModelRecommendation = {
  model: string;
  family: string;
  label?: string;
  tier?: string;
  use_case?: string;
  reason: string;
  estimated_download_size_gb: number;
  estimated_tokens_per_second: string;
  estimated_voice_latency: string;
  quantization: string;
};

export type StartupStatus = {
  hardware: HardwareInfo;
  recommendation: ModelRecommendation;
};

export type CompanionChatResponse = {
  reply: string;
  model: string;
  context: {
    humanization: {
      initial_delay_ms: number;
      optional_phrase: string | null;
      typing_animation: boolean;
      natural_pacing: boolean;
    };
  };
};

export type CompanionRetrievalResponse = {
  text: string;
  dataset_context: {
    available: boolean;
    world_memories: Array<Record<string, unknown>>;
    dialogue_examples: Array<Record<string, unknown>>;
  };
};

export type ModelCatalogItem = {
  model: string;
  family: string;
  label: string;
  tier: string;
  use_case: string;
  estimated_download_size_gb: number;
  quantization: string;
  installed: boolean;
  selected: boolean;
};

export type ModelCatalogResponse = {
  recommended_model: string;
  selected_model: string;
  ollama_installed: boolean;
  ollama_running: boolean;
  models: ModelCatalogItem[];
};

export type VoiceStatusResponse = {
  stt: {
    engine: string;
    available: boolean;
    model: string;
  };
  tts: {
    engine: string;
    piper_available: boolean;
    piper_model_configured: boolean;
    windows_sapi_fallback: boolean;
  };
};

export type VoiceChatResponse = {
  user_text: string;
  reply: string;
  model: string;
  audio_base64: string;
  audio_mime: string;
  context: CompanionChatResponse["context"];
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8011";

export class ApiRequestError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
  }
}

async function apiError(response: Response, fallback: string): Promise<ApiRequestError> {
  const body = await response.text();
  let message = body || fallback;
  let code: string | undefined;

  try {
    const parsed = JSON.parse(body);
    const detail = parsed.detail ?? parsed;
    if (typeof detail === "string") {
      message = detail;
    } else if (detail && typeof detail === "object") {
      code = typeof detail.code === "string" ? detail.code : undefined;
      message = typeof detail.message === "string" ? detail.message : message;
    }
  } catch {
    // Keep the raw body when the server returns plain text.
  }

  return new ApiRequestError(message, response.status, code);
}

export async function getStartupStatus(): Promise<StartupStatus> {
  const response = await fetch(`${API_BASE_URL}/api/startup`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Startup status request failed: ${response.status}`);
  }

  return response.json();
}

export async function sendCompanionMessage(userText: string, model?: string): Promise<CompanionChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/companion/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      user_text: userText,
      model
    })
  });

  if (!response.ok) {
    throw await apiError(response, `Companion chat request failed: ${response.status}`);
  }

  return response.json();
}

export async function getModelCatalog(): Promise<ModelCatalogResponse> {
  const response = await fetch(`${API_BASE_URL}/api/models`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Model catalog request failed: ${response.status}`);
  }

  return response.json();
}

export async function selectModel(model: string): Promise<{ selected_model: string }> {
  const response = await fetch(`${API_BASE_URL}/api/models/select`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ model })
  });

  if (!response.ok) {
    throw await apiError(response, `Select model request failed: ${response.status}`);
  }

  return response.json();
}

export async function getCompanionRetrieval(text: string): Promise<CompanionRetrievalResponse> {
  const url = new URL(`${API_BASE_URL}/api/companion/retrieval`);
  url.searchParams.set("text", text);
  const response = await fetch(url, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw await apiError(response, `Companion retrieval request failed: ${response.status}`);
  }

  return response.json();
}

export async function getVoiceStatus(): Promise<VoiceStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/api/voice/status`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Voice status request failed: ${response.status}`);
  }

  return response.json();
}

export async function sendVoiceMessage(audio: Blob, model?: string): Promise<VoiceChatResponse> {
  const formData = new FormData();
  formData.append("audio", audio, "voice.webm");
  if (model) {
    formData.append("model", model);
  }

  const response = await fetch(`${API_BASE_URL}/api/voice/chat`, {
    method: "POST",
    body: formData
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Voice chat request failed: ${response.status}`);
  }

  return response.json();
}
