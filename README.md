# Local Companion AI MVP

一个完全本地运行、Windows 优先的 AI 陪伴助手 MVP。第一版只做核心闭环：

启动 -> 硬件检测 -> 模型推荐 -> Ollama 模型准备 -> 人格创建 -> 语音聊天。

不做 Agent，不接日历、邮件、微信，不依赖云端 API，不引入数据库。

## 1. 完整系统架构图

```mermaid
flowchart TD
    User["用户"] --> UI["Next.js / React UI<br/>极简深色语音界面"]

    UI --> API["FastAPI Backend<br/>localhost"]

    API --> Hardware["硬件检测模块<br/>CPU / RAM / GPU / VRAM / Disk / OS"]
    API --> Recommend["模型推荐引擎<br/>本地规则"]
    API --> OllamaCtl["Ollama 管理<br/>检测安装 / pull 模型 / 流式生成"]
    API --> Persona["人格模块<br/>persona.json"]
    API --> Memory["长期记忆摘要<br/>memory.json"]
    API --> Prompt["人格稳定器<br/>系统 Prompt 构建"]
    API --> Voice["语音流水线"]

    Voice --> STT["Faster-Whisper<br/>Mic -> Text"]
    STT --> LLM["Ollama<br/>Text -> Stream"]
    LLM --> TTS["Piper<br/>Text -> Audio"]
    TTS --> Speaker["Speaker"]

    Persona --> Prompt
    Memory --> Prompt
    Prompt --> LLM

    API --> Storage["JSON Storage<br/>backend/data/*.json"]
```

## 2. 项目目录结构

```text
local-companion-ai/
  README.md
  backend/
    app/
      main.py
      schemas.py
      core/
        hardware.py
        model_recommender.py
        persona.py
        prompt_builder.py
        storage.py
      services/
        ollama.py
        voice.py
    data/
      .gitkeep
    requirements.txt
  frontend/
    app/
      globals.css
      layout.tsx
      page.tsx
    lib/
      api.ts
    package.json
    tsconfig.json
    next.config.mjs
```

## 3. MVP 开发路线图

### Milestone 1: 启动与推荐

- Windows 硬件检测：CPU、RAM、GPU、VRAM、磁盘、OS。
- 模型推荐规则：无独显、RAM 档位、VRAM 档位、Apple Silicon Unified Memory。
- 前端主页展示当前人格、模型名称、响应速度、硬件状态。

### Milestone 2: 本地模型准备

- 检测 Ollama 是否安装。
- 未安装时提示用户下载安装。
- 已安装时执行 `ollama pull MODEL_NAME`。
- 展示下载状态。

### Milestone 3: 人格向导

- 首次启动生成 `backend/data/persona.json`。
- 固定人格参数，不做复杂角色系统。
- 每轮对话前构建稳定系统 Prompt。

### Milestone 4: 语音聊天闭环

- Mic 录音上传到 FastAPI。
- Faster-Whisper 本地转写。
- Ollama 流式生成。
- Piper 本地 TTS 播放。
- 支持连续对话、打断、流式 UI。

### Milestone 5: 长期记忆摘要

- 每次会话结束生成轻量摘要。
- 写入 `backend/data/memory.json`。
- 不保存完整聊天记录。

## 4. 第一版代码框架

当前仓库已经包含第一版代码框架：

- 后端入口：[backend/app/main.py](backend/app/main.py)
- 硬件检测：[backend/app/core/hardware.py](backend/app/core/hardware.py)
- 模型推荐：[backend/app/core/model_recommender.py](backend/app/core/model_recommender.py)
- 前端首页：[frontend/app/page.tsx](frontend/app/page.tsx)

## 本地启动

一键启动聊天页：

```powershell
.\scripts\start_chat_page.ps1
```

默认地址：

```text
http://127.0.0.1:3011
```

后端默认运行在：

```text
http://127.0.0.1:8011
```

后端：

```powershell
cd backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：

```powershell
cd frontend
npm install
npm run dev
```

打开：

```text
http://localhost:3000
```

## Voice Runtime

当前语音链路：

```text
Browser Mic -> FastAPI -> Faster-Whisper small -> Ollama -> Piper -> Browser playback
```

本机已验证：

- Ollama: `qwen3:14b`
- STT: `faster-whisper` / `small`
- TTS: Piper / `zh_CN-huayan-medium`

Whisper 模型缓存放在：

```text
C:\Users\Amadeus\.local_ai_companion\models\whisper
```

Piper 程序和声音模型放在：

```text
backend/vendor/piper
backend/models/piper
```

如果项目路径包含中文，后端会尝试创建 `P:` 临时映射来绕开 Piper/espeak 的非 ASCII 路径问题。

## Companion Dataset RAG

`dataset/` 里的语料已经接入后端。每轮文字聊天会根据用户输入，从：

- `dataset/world_memory.md`
- `dataset/dialogues.jsonl`

检索少量相关记忆和风格样例，注入系统 Prompt。它不会把整套语料全部塞给模型，也不会调用云端服务。

调试本轮召回：

```text
GET http://127.0.0.1:8011/api/companion/retrieval?text=今天看到海边夕阳了
```

对话质量回归：

```powershell
python .\scripts\quality_regression.py
```

真实接口自测：

```powershell
python .\scripts\dialogue_self_test.py --model qwen3:14b
```

这个脚本会请求本地 `/api/companion/chat`，覆盖日常观察、旅行、想念某人、项目想法、纠正反馈和低信息输入。测试前会备份 `backend/data/*.json` 状态文件，结束后恢复，避免把测试对话写进你的个人记忆。报告会写到：

```text
backend/data/tmp/dialogue_self_test_report.json
```
