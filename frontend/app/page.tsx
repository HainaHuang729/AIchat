"use client";

import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { Cpu, HardDrive, MemoryStick, Send, Sparkle } from "lucide-react";
import {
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

  async function handleModelChange(model: string) {
    setSelectedModel(model);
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

    setInput("");
    setError("");
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", text }]);

    try {
      const result = await sendCompanionMessage(text, selectedModel || startup?.recommendation.model);
      window.setTimeout(() => {
        setMessages((current) => [...current, { role: "companion", text: result.reply }]);
        setIsSending(false);
      }, Math.min(result.context.humanization.initial_delay_ms, 900));
    } catch {
      setError("Ollama 没连上，或者当前模型还没下载。");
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
                {model.label}
              </option>
            ))}
          </select>
          <span className="model-pill">{selectedModel || startup?.recommendation.model || "检测中"}</span>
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
        <button aria-label="发送" disabled={isSending || !input.trim()} type="submit">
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
