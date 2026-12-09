# JARVIS — Local AI Desktop & Developer Assistant

JARVIS is a **local-first AI assistant for Windows** that combines an Ollama-powered language-model layer, a React dashboard, and a FastAPI backend. It brings chat, developer workflows, computer tools, optional voice and vision capabilities, local memory, and approval-gated actions into one project.

The project is designed to keep core model inference and desktop workflows on your machine after the required models and dependencies have been installed. Network access is still needed for tasks such as web search, browser navigation, and initial model downloads.

> **Project status:** Active development / portfolio project. Desktop automation and system-changing actions should be used carefully. Review approval prompts and keep dangerous actions disabled unless you explicitly need them.

## Highlights

- **Local AI:** Routes coding and general requests to configured Ollama models.
- **Agent workflow:** Uses planning, tool registration, execution, and observation components to coordinate tasks.
- **Developer tools:** Supports workspace inspection, source-code reading/searching, and development workflows.
- **Desktop tools:** Includes file operations, application interaction, terminal tooling, and browser automation.
- **Approval controls:** Sensitive developer actions use short-lived, single-use approvals; dangerous actions are disabled by default.
- **Voice:** Optional local speech recognition with Faster Whisper and Windows speech synthesis.
- **Vision:** Optional screenshot capture and analysis through a locally configured Ollama vision model.
- **Memory:** Supports local JSON storage and optional MongoDB persistence.
- **Dashboard and API:** React frontend backed by a FastAPI service.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Local AI | Ollama; Faster Whisper for speech recognition |
| Persistence | Local JSON; optional MongoDB through Motor |
| Automation | Playwright, PyAutoGUI, Windows UI automation tools |

## Repository structure

```text
JARVIS/
├── backend/
│   ├── app/
│   │   ├── agent/       # Planning, execution, observation and orchestration
│   │   ├── api/         # FastAPI routes
│   │   ├── core/        # Configuration and logging
│   │   ├── db/          # Local and MongoDB persistence
│   │   ├── developer/   # Workspace and process management
│   │   ├── llm/         # Ollama providers and model routing
│   │   ├── security/    # Permissions, approvals and audit logging
│   │   ├── tools/       # Built-in assistant and computer tools
│   │   ├── vision/      # Screenshot analysis
│   │   └── voice/       # Speech recognition and synthesis
│   ├── tests/
│   └── requirements.txt
├── frontend/            # React + TypeScript dashboard
├── docs/                # Project documentation
├── .env.example
└── README.md
```

## Requirements

- Windows 10 or 11 for the full desktop automation experience.
- Python 3.11 or newer.
- Node.js 20.19 or newer and npm.
- [Ollama](https://ollama.com/) installed and running locally.
- Optional: MongoDB, microphone/audio drivers, and a compatible local vision model.

Some desktop automation and Windows speech features are platform-specific. On other operating systems, support is limited to the parts that do not depend on Windows automation or SAPI.

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/SyedZaki03/JARVIS.git
cd JARVIS
```

### 2. Set up the backend

```powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

If PowerShell blocks virtual-environment activation, invoke the environment's Python executable directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Set up the frontend

Open another terminal at the repository root:

```powershell
cd frontend
npm ci
```

### 4. Install the Playwright browser

After installing backend dependencies, run this from the `backend` directory:

```powershell
.\venv\Scripts\python.exe -m playwright install chromium
```

## Configuration

Edit `backend/.env`. The root `.env.example` contains placeholders; never commit real credentials.

| Variable | Default / purpose |
| --- | --- |
| `HOST` | `127.0.0.1` — local backend bind address |
| `PORT` | `8000` — API port |
| `CORS_ORIGINS` | Allowed frontend origins |
| `API_AUTH_TOKEN` | Optional bearer token for non-loopback API clients |
| `OLLAMA_BASE_URL` | `http://localhost:11434` |
| `OLLAMA_MODEL` | `llama3.2` — default/fallback model |
| `OLLAMA_CODING_MODEL` | `qwen2.5-coder:latest` |
| `OLLAMA_GENERAL_MODEL` | `mistral:latest` |
| `WHISPER_MODEL` | `base` — local speech recognition model |
| `WAKE_WORD_MODEL` | `tiny` — wake-phrase model |
| `WHISPER_DEVICE` | `cpu` |
| `WHISPER_COMPUTE_TYPE` | `int8` |
| `MONGODB_URI` | Optional MongoDB connection string |
| `MONGODB_DATABASE` | `jarvis_db` |
| `ALLOW_DANGEROUS_ACTIONS` | `false` — keep disabled unless required |

Keep the API bound to loopback for normal local use. CORS is not authentication. Do not expose the backend to an untrusted network.

## Download local models

Run these commands after installing Ollama:

```powershell
ollama pull llama3.2
ollama pull qwen2.5-coder:latest
ollama pull mistral:latest
ollama list
```

For optional screenshot analysis, you can also download a compatible vision model, such as:

```powershell
ollama pull llava
```

JARVIS does not automatically download Ollama models. First-time model downloads require an internet connection.

## Run JARVIS

Start the backend from the `backend` directory:

```powershell
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
cd frontend
npm run dev
```

Open the dashboard at:

- Frontend: [http://localhost:5173](http://localhost:5173)
- API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health endpoint: [http://127.0.0.1:8000/api/v1/health](http://127.0.0.1:8000/api/v1/health)

## Security model

JARVIS can interact with files, applications, processes, and terminal commands. Treat it as privileged software.

- Keep the backend on loopback unless remote access is genuinely needed.
- Configure authentication for non-loopback API clients.
- Review approval prompts before authorizing system-changing actions.
- Keep `ALLOW_DANGEROUS_ACTIONS=false` unless you understand the consequences.
- Approval tokens are intended to be short-lived, single-use, and bound to the pending action and its arguments.
- The automation kill switch is designed to stop tool execution.
- Do not commit `.env` files, credentials, runtime memory, audit logs, screenshots, or scratch data.

## Tests and quality checks

Run backend checks from `backend`:

```powershell
.\venv\Scripts\python.exe -m compileall -q app tests
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run frontend checks from `frontend`:

```powershell
npm ci
npm run lint
npx tsc --noEmit -p tsconfig.json
npm run build
```

The repository includes a GitHub Actions workflow that runs backend and frontend checks on pushes and pull requests to `main`. Passing CI confirms those configured checks passed; it does not guarantee every hardware-dependent feature works on every machine.

## Current limitations

- Full desktop automation and Windows SAPI speech output target Windows.
- Ollama must be installed and running locally for local language-model features.
- First-time language and speech model downloads require internet access.
- Voice features depend on compatible microphone and audio drivers.
- MongoDB is optional; local JSON persistence is available for supported data.
- Web search and browser navigation require internet access.
- Model quality, response time, and hardware requirements depend on the selected local models.

## Contributing

Issues and focused pull requests are welcome. For changes involving terminal execution, process control, file operations, or permissions, include tests that cover both authorized and unauthorized behavior.

---

Built by [Syed Zaki Ul Hassan](https://github.com/SyedZaki03).
