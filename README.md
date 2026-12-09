# JARVIS - Windows Personal AI Assistant

JARVIS is a modular, local-first personal AI assistant built for Windows. It combines local Large Language Models (**Ollama**), system automation, web browsing, screen vision, voice synthesis/recognition, and persistent memory into a strict permission-governed architecture.

---

## 🎯 Architecture Overview & System Flow

JARVIS is designed around an iterative **Plan → Execute → Observe → Re-plan** agent loop:

```
 User Input (Text / Voice)
        │
        ▼
   JARVIS Agent (Orchestrator)
        │
        ├──▶ Memory & Context Retrieval (MongoDB / Working Memory)
        ├──▶ Screen & Vision Context (Optional Screenshot Engine)
        │
        ▼
   Planning & Tool Selection (Ollama Local LLM Provider)
        │
        ▼
   Permission Engine Evaluation
   ├── SAFE              ➔ Auto-executes tool
   ├── CONFIRM_REQUIRED  ➔ Prompts User via UI for confirmation
   └── DANGEROUS         ➔ Blocked by policy / Requires explicit override
        │
        ▼
   Tool Execution Layer (Windows Automation, Web Playwright, Shell, Files)
        │
        ▼
   Observation & Verification Loop
        │
        ▼
 Final Response Generation (Text UI + Windows SAPI Text-to-Speech)
```

---

## 🏗️ Layer Separation

JARVIS enforces strict boundary isolation across 12 architecture layers:

| Layer | Responsibility | Path |
|---|---|---|
| **UI** | Modern React dashboard for chat, real-time agent status, and permission approvals. | `frontend/` |
| **API** | FastAPI REST & WebSockets router layer bridging frontend and backend agent loop. | `backend/app/api/` |
| **Agent** | Core orchestrator handling state, plan decomposition, observation loops, and re-planning. | `backend/app/agent/` |
| **LLM Provider** | Pluggable interface (`BaseLLMProvider`) supporting Ollama by default with zero paid API keys. | `backend/app/llm/` |
| **Tool Registry** | Central tool indexing, schema definitions, and input parameter validation. | `backend/app/tools/` |
| **Security** | Permission policy engine (`SAFE`, `CONFIRM_REQUIRED`, `DANGEROUS`). | `backend/app/security/` |
| **Memory** | Ephemeral short-term working context and long-term vector/MongoDB memory integration. | `backend/app/memory/` |
| **Database** | Asynchronous MongoDB connection manager for persistent state and history. | `backend/app/db/` |
| **Voice** | Offline Speech-to-Text (Faster Whisper) and Windows SAPI Text-to-Speech (`pyttsx3`). | `backend/app/voice/` |
| **Vision** | Screenshot capture and visual context processing abstraction. | `backend/app/vision/` |
| **Automation** | Windows GUI automation (`pywinauto`/`pyautogui`) and Web browser automation (`Playwright`). | `backend/app/tools/` |
| **Logging & Config** | Unified environment parsing via `pydantic-settings` and structured log management. | `backend/app/core/` |

---

## 🔒 Security & Permission Model

JARVIS **never** runs dangerous computer actions silently. Actions are categorized by policy:

- **`SAFE`**: Read-only queries, status checks, non-destructive file reads, time/system specs. Executed automatically.
- **`CONFIRM_REQUIRED`**: Modifying user files, opening applications, navigating external websites, or executing system commands. Requires real-time confirmation in the UI.
- **`DANGEROUS`**: Permanent file deletion (`rmdir /s`, `del /f`), Windows shutdown/restart, installing administrative drivers, or modifying critical system settings. Blocked by default unless administrative override is enabled.

---

## 🛠️ Technology Stack

- **Frontend**: React 18, Vite, Tailwind CSS, Framer Motion, Lucide Icons
- **Backend**: Python 3.11+, FastAPI, Uvicorn, Pydantic v2
- **AI & LLM**: Ollama (`llama3.2` / `qwen2.5` local models by default)
- **Database**: MongoDB (Async Motor driver)
- **Automation**: Playwright (Web), `pywinauto` / `pyautogui` (Windows Desktop)
- **Voice**: Faster Whisper (offline Speech-to-Text), Windows SAPI via `pyttsx3` (offline Text-to-Speech)

---

## 🚀 Getting Started

### Prerequisites
1. **Python**: 3.11 or higher
2. **Node.js**: v18+ and `npm`
3. **Ollama**: Installed locally from [ollama.com](https://ollama.com)
   ```bash
   ollama pull llama3.2
   ```
4. **MongoDB**: Installed locally or accessible via URL.

### Running without internet

JARVIS chat runs through the local Ollama service. Internet is only needed to install Ollama and download models the first time. After that, start Ollama and keep the models on disk; JARVIS can use them while the computer is offline. Browser search and website actions still need a network connection. JARVIS routes coding requests to Qwen 2.5 Coder, general responses to Mistral, and computer actions to the default Llama model. If a specialist model is missing, the dashboard shows that and JARVIS falls back to Llama.

Voice transcription and wake-word phrase detection use Faster Whisper locally. The configured models (`WHISPER_MODEL`, default `base`, and `WAKE_WORD_MODEL`, default `tiny`) are downloaded from Hugging Face the first time they are loaded, so perform that first run while online. The cached models then work offline. Text-to-speech uses Windows SAPI through `pyttsx3`; it does not use Piper. Microphone capture for wake-word listening uses SpeechRecognition/PyAudio locally; audio is not sent to Google.

```bash
ollama pull llama3.2
ollama pull qwen2.5-coder:latest
ollama pull mistral:latest
ollama list
```

Set `OLLAMA_MODEL`, `OLLAMA_CODING_MODEL`, or `OLLAMA_GENERAL_MODEL` in `backend/.env` to names shown by `ollama list` if you use different local models. JARVIS does not download models automatically.

### API network access

The backend binds to `127.0.0.1` by default. API requests from non-loopback clients are denied unless `API_AUTH_TOKEN` is configured in `backend/.env` and sent as `Authorization: Bearer <token>`. The shipped browser UI is intended to run on the same device; remote browser access is not configured. CORS is not authentication. Do not expose the backend through an untrusted proxy or network.

### Checks

```bash
# Backend unit and API security tests
cd backend
python -m unittest discover -s tests -v

# Frontend lint and production build
cd ../frontend
npm run lint
npm run build
```

### Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to access the JARVIS interface.
