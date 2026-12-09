# JARVIS

JARVIS is a local-first personal assistant for Windows. It uses Ollama for local language models and provides a React dashboard, computer tools, optional voice and vision features, persistent memory, and an approval workflow for actions that can change your system.

JARVIS can run its chat and core automation without an internet connection once Ollama models and Faster Whisper models have been downloaded. Web search and browser navigation need a network connection.

## Features

- Routes coding requests to Qwen 2.5 Coder, general responses to Mistral, and other requests to the configured default Ollama model.
- Uses a planner, tool registry, executor, and observer to select and report computer actions.
- Lists, searches, reads, creates, copies, moves, renames, and deletes files through tools.
- Supports application control, terminal commands, browser automation, and development workflows.
- Uses explicit one-time approval tokens for actions that need confirmation. Dangerous actions remain blocked unless enabled in configuration.
- Provides optional local speech recognition with Faster Whisper and Windows speech synthesis through SAPI/pyttsx3.
- Captures screenshots and can analyze them with a local Ollama vision model.
- Stores assistant memory locally in JSON and can use MongoDB for persistent storage.
- Exposes a FastAPI API to the local React dashboard.

## Technology

- Frontend: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide
- Backend: Python 3.11+, FastAPI, Uvicorn, Pydantic v2
- Local AI: Ollama; Faster Whisper for speech recognition
- Optional persistence: MongoDB through Motor, with local JSON fallback
- Desktop and browser automation: pyautogui, pywinauto on Windows, and Playwright

## Repository layout

~~~text
backend/
  app/
    agent/       planner, executor, observer, orchestrator
    api/         FastAPI routes
    core/        settings and logging
    db/          MongoDB and local memory stores
    developer/   workspace and process management
    llm/         Ollama provider and model routing
    security/    API access, permissions, audit logging
    tools/       built-in computer and assistant tools
    vision/      screenshot analysis
    voice/       local speech recognition and synthesis
  tests/
frontend/
  src/           React application
docs/            architecture and coding conventions
README.md
~~~

## Requirements

- Windows 10/11 is the supported desktop automation platform.
- Python 3.11 or newer.
- Node.js 20.19 or newer and npm.
- Ollama installed locally.
- A microphone is required for wake-word listening. Windows audio support uses PyAudio.
- MongoDB is optional. Without it, memory and assistant state use local JSON files.
- A local Ollama vision model such as llava is optional; screenshot analysis falls back to local inspection if the model is unavailable.

## Install

Clone the repository, then configure and install the backend:

~~~powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example .env
~~~

If PowerShell blocks activation, run the virtual environment interpreter directly (for example, .\venv\Scripts\python.exe -m pip install -r requirements.txt).

Install frontend dependencies from the lock file:

~~~powershell
cd ..\frontend
npm ci
~~~

For Linux/macOS, Python and frontend setup are similar, but Windows desktop automation and SAPI voice output are unavailable. The project is primarily designed for Windows.

For browser automation, install the Playwright browser once after installing the backend dependencies:

~~~powershell
.envScriptspython.exe -m playwright install chromium
~~~

## Configure

Edit backend/.env. The root .env.example contains placeholders only.

| Variable | Default | Purpose |
|---|---|---|
| HOST | 127.0.0.1 | Backend bind address. Keep loopback for local use. |
| PORT | 8000 | Backend port. |
| CORS_ORIGINS | Local Vite origins | Browser origins allowed by CORS, as a JSON array. |
| API_AUTH_TOKEN | Empty | Required as a bearer token for non-loopback API clients. |
| OLLAMA_BASE_URL | http://localhost:11434 | Local Ollama address. |
| OLLAMA_MODEL | llama3.2 | Default/fallback local model. |
| OLLAMA_CODING_MODEL | qwen2.5-coder:latest | Model for coding requests. |
| OLLAMA_GENERAL_MODEL | mistral:latest | Model for general responses. |
| WHISPER_MODEL | base | Faster Whisper model for uploaded audio. |
| WAKE_WORD_MODEL | tiny | Smaller Faster Whisper model for wake phrase detection. |
| WHISPER_DEVICE | cpu | Whisper inference device. |
| WHISPER_COMPUTE_TYPE | int8 | Whisper compute mode. |
| MONGODB_URI | Empty | Optional MongoDB connection string. MONGODB_URL is accepted for compatibility. |
| MONGODB_DATABASE | jarvis_db | MongoDB database name. |
| ALLOW_DANGEROUS_ACTIONS | false | Keep false to block dangerous tool actions. |

Do not commit .env files or credentials. Keep the backend bound to loopback unless remote access is necessary. Remote API access requires API_AUTH_TOKEN; CORS is not authentication. The browser UI does not currently provide a remote token entry flow, so remote clients should call the API directly with a bearer token.

## Ollama models

Install and download models while online:

~~~powershell
ollama pull llama3.2
ollama pull qwen2.5-coder:latest
ollama pull mistral:latest
ollama list
~~~

JARVIS does not download language models automatically. The health endpoint reports model availability and routing. If a specialist model is missing, routing falls back to the configured default model. For screenshot analysis, optionally run ollama pull llava.

## Run

Start the backend in one terminal:

~~~powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
~~~

Start the dashboard in a second terminal:

~~~powershell
cd frontend
npm run dev
~~~

Open http://localhost:5173. The API documentation is at http://127.0.0.1:8000/docs, and the local readiness endpoint is http://127.0.0.1:8000/api/v1/health.

## Voice and vision

Faster Whisper processes audio locally. Its model files are downloaded the first time each configured model is loaded; after that, transcription works offline. SpeechRecognition and PyAudio capture microphone audio locally; JARVIS does not send voice audio to Google's recognition service. Windows text-to-speech uses SAPI through pyttsx3. Hardware and OS audio drivers are required for microphone and speech output.

Vision captures screenshots locally and sends the image only to the configured local Ollama model when that model is available. Screenshot files are stored under the runtime screenshots directory; treat captures as private data.

## Security and permissions

- The API binds to loopback by default. Off-device requests require a configured bearer token, including requests forwarded through a proxy.
- CORS controls browser access and does not authenticate clients.
- Exact allowlisted terminal queries can run without confirmation. Other terminal commands and arbitrary development/test/linter commands require confirmation.
- Developer API endpoints that start or stop processes use short-lived approval tokens. Workspace startup shows the configured commands and working directory before running them.
- Approval tokens are random, short-lived, single-use, and bound to the pending tool and arguments. A client-supplied confirmation boolean does not authorize an action.
- Dangerous actions are blocked by default. Keep ALLOW_DANGEROUS_ACTIONS=false unless you understand the impact.
- The automation kill switch blocks tool execution.
- Never expose the backend publicly without a carefully configured trusted network and token. Keep credentials in local environment files.
- Runtime memory, audit data, screenshots, and scratch files are local data and should not be committed.

## Tests and checks

Backend tests use the standard library test runner:

~~~powershell
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v
.\venv\Scripts\python.exe -m compileall -q app tests
~~~

Frontend checks:

~~~powershell
cd frontend
npm ci
npm run lint
npx tsc --noEmit -p tsconfig.json
npm run build
~~~

## Limitations

- Desktop automation and SAPI voice output target Windows; Linux/macOS support is limited to backend/frontend development and unit tests.
- First-time model downloads need internet access. Ollama must be installed and running locally for chat and model-based vision.
- Speech recognition needs Faster Whisper models and compatible microphone/audio drivers.
- MongoDB is optional; if unavailable, local JSON persistence is used.
- Browser search and navigation require internet access. Local chat, local inference, and cached voice models work offline.
- JARVIS is an automation tool that can affect files and applications. Review each approval prompt carefully and keep dangerous actions disabled unless needed.
