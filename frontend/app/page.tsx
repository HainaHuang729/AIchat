"use client";

import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { Cpu, HardDrive, MemoryStick, Send, Sparkle } from "lucide-react";
import {
  ApiRequestError,
  getModelCatalog,
  getStartupStatus,
  selectModel,
  sendCompanionMessage,
  type ModelCatalogResponse,
  type StartupStatus
} from "../lib/api";

type ChatMessage = {
  role: "user" | "companion";
  text: string;
};

export default function Home() {
  const [startup, setStartup] = useState<StartupStatus | null>(null);
  const [catalog, setCatalog] = useState<ModelCatalogResponse | null>(null);
  const [selectedModel, setSelectedModel] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: "companion", text: "来了。" }
  ]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");
  const messageEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    getStartupStatus()
      .then(setStartup)
      .catch(() => setError("后端还没连上。"));
    getModelCatalog()
      .then((result) => {
        setCatalog(result);
        setSelectedModel(result.selected_model);
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    messageEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, isSending]);

  const hardwareLine = useMemo(() => {
    if (!startup) {
      return "检测中";
    }
    const gpu = startup.hardware.gpus[0];
    const gpuText = gpu ? `${gpu.name}${gpu.vram_gb ? ` / ${gpu.vram_gb}GB` : ""}` : "无独显";
    return `${startup.hardware.ram_gb}GB RAM · ${gpuText}`;
  }, [startup]);

  const selectedModelInfo = useMemo(
    () => catalog?.models.find((model) => model.model === selectedModel) ?? null,
    [catalog, selectedModel]
  );

  const modelStatus = useMemo(() => {
    if (!catalog) {
      return { text: "模型检测中", tone: "muted" };
    }
    if (!catalog.ollama_installed) {
      return { text: "Ollama 未安装", tone: "danger" };
    }
    if (!catalog.ollama_running) {
      return { text: "Ollama 未启动", tone: "danger" };
    }
    if (!selectedModelInfo) {
      return { text: "模型检测中", tone: "muted" };
    }
    if (!selectedModelInfo.installed) {
      return { text: "模型未下载", tone: "warning" };
    }
    return { text: "Ollama 运行中 · 已安装", tone: "ok" };
  }, [catalog, selectedModelInfo]);

  const canSend = Boolean(input.trim() && !isSending && selectedModel && catalog?.ollama_running && selectedModelInfo?.installed);

  async function handleModelChange(model: string) {
    setSelectedModel(model);
    const picked = catalog?.models.find((item) => item.model === model);
    if (picked && !picked.installed) {
      setError("这个模型还没下载，先切回已安装模型。");
    } else {
      setError("");
    }
    try {
      const result = await selectModel(model);
      setSelectedModel(result.selected_model);
    } catch {
      setError("模型切换失败。");
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || isSending) {
      return;
    }
    if (!selectedModel) {
      setError("模型状态还没加载完。");
      return;
    }
    if (!catalog?.ollama_installed) {
      setError("Ollama 还没安装。");
      return;
    }
    if (!catalog.ollama_running) {
      setError("Ollama 没启动。");
      return;
    }
    if (!selectedModelInfo?.installed) {
      setError("当前模型还没下载，先切回 Qwen3 14B。");
      return;
    }

    setInput("");
    setError("");
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", text }]);

    try {
      const result = await sendCompanionMessage(text, selectedModel);
      window.setTimeout(() => {
        setMessages((current) => [...current, { role: "companion", text: result.reply }]);
        setIsSending(false);
      }, Math.min(result.context.humanization.initial_delay_ms, 900));
    } catch (requestError) {
      if (requestError instanceof ApiRequestError) {
        const messageByCode: Record<string, string> = {
          ollama_not_installed: "Ollama 还没安装。",
          ollama_not_running: "Ollama 没启动。",
          model_not_installed: "当前模型还没下载，先切回 Qwen3 14B。",
          model_request_failed: requestError.message.includes("timed out") ? "模型响应超时。" : "模型请求失败。"
        };
        setError(requestError.code ? messageByCode[requestError.code] ?? requestError.message : requestError.message);
      } else {
        setError("后端没连上。");
      }
      setIsSending(false);
    }
  }

  return (
    <main className="chat-shell">
      <header className="chat-header">
        <div className="brand">
          <span className="brand-mark">
            <Sparkle size={18} />
          </span>
          <div>
            <strong>缪缪</strong>
            <span>本地文字聊天</span>
          </div>
        </div>

        <div className="header-controls">
          <select
            aria-label="选择模型"
            onChange={(event) => handleModelChange(event.target.value)}
            value={selectedModel || startup?.recommendation.model || ""}
          >
            {catalog?.models.map((model) => (
              <option key={model.model} value={model.model}>
                {model.label}{model.model === catalog.recommended_model ? " · 推荐" : ""}{model.installed ? "" : " · 未下载"}
              </option>
            ))}
          </select>
          <span className="model-pill">{selectedModel || startup?.recommendation.model || "检测中"}</span>
          <span className={`model-pill ${modelStatus.tone}`}>{modelStatus.text}</span>
        </div>
      </header>

      <section className="hardware-strip" aria-label="本机状态">
        <StatusItem icon={<Cpu size={16} />} label="CPU" value={startup?.hardware.cpu ?? "检测中"} />
        <StatusItem icon={<MemoryStick size={16} />} label="内存 / 显卡" value={hardwareLine} />
        <StatusItem
          icon={<HardDrive size={16} />}
          label="磁盘"
          value={startup ? `${startup.hardware.disk_free_gb}GB free` : "检测中"}
        />
      </section>

      <section className="conversation" aria-label="聊天">
        <div className="message-list">
          {messages.map((message, index) => (
            <div className={`bubble ${message.role}`} key={`${message.role}-${index}`}>
              {message.text}
            </div>
          ))}
          {isSending ? <div className="bubble companion pending">嗯……</div> : null}
          <div ref={messageEndRef} />
        </div>
      </section>

      <form className="composer" onSubmit={handleSubmit}>
        <input
          aria-label="输入消息"
          autoFocus
          disabled={isSending}
          onChange={(event) => setInput(event.target.value)}
          placeholder={error || "说点什么"}
          value={input}
        />
        <button aria-label="发送" disabled={!canSend} type="submit">
          <Send size={20} />
        </button>
      </form>
    </main>
  );
}

function StatusItem({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="status-item">
      <span className="status-icon">{icon}</span>
      <span className="status-label">{label}</span>
      <span className="status-value">{value}</span>
    </div>
  );
}
