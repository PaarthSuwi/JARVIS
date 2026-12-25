# JARVIS — Intelligent AI Assistant

```
     ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
     ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
     ██║███████║██████╔╝██║   ██║██║███████╗
██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
 ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
```

A modular AI assistant featuring a FastAPI backend, ReAct tool-calling agent loop, SQLite + optional vector memory, terminal CLI, and a React + Three.js web UI. Works **out-of-the-box in local offline mode** at zero cost, or with Bring-Your-Own-Key (BYOK) OpenAI, Google Gemini, or local Ollama models.

---

## Quick Start (Zero-Cost Offline Mode)

JARVIS defaults to `MODEL_PROVIDER=offline` when no API key is configured, so chat, tool execution (`get_time`, `list_files`, `read_file`, `write_file`, `run_python`), streaming, and memory persistence all work locally without external API calls.

### Backend

```bash
# 1. Create and activate a Python 3.11+ virtual environment
python -m venv .venv
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# Linux / macOS:        source .venv/bin/activate

# 2. Install backend dependencies
pip install -r requirements.txt

# 3. (Optional) Copy environment template to customize provider/keys
cp .env.example .env

# 4. Start the FastAPI server
python main.py
```

Open `http://localhost:8000/docs` for interactive Swagger API docs, or start the terminal UI:

```bash
python main.py --mode terminal
```

### Frontend (Web UI)

Requires Node.js 20+ / 22+.

```bash
cd frontend
npm install
npm run dev
```

To build and lint the frontend:

```bash
cd frontend
npm run lint
npm run build
```

Set `VITE_API_BASE_URL` (defaults to `http://localhost:8000` in dev mode and `/api` in production builds behind `frontend/nginx.conf`) if your backend runs on a different host/port.

---

## Environment Variables

See [`.env.example`](.env.example) for the full configuration template.

| Variable | Required | Default | Description |
|---|---|---|---|
| `MODEL_PROVIDER` | No | `offline` | Provider: `offline`, `groq`, `openrouter`, `google`, `gemini`, `ollama`, `openai`, `azure`, `custom` |
| `API_KEY` | No | `""` | Optional free-tier / BYOK API key for Groq / OpenRouter / Gemini / OpenAI (blank uses offline mode) |
| `BASE_URL` | No | `https://api.openai.com/v1` | Auto-set for `groq`, `openrouter`, `google`, `ollama`; override for custom endpoints |
| `MODEL_NAME` | No | `jarvis-offline` | Model identifier (e.g. `llama-3.3-70b-versatile`, `meta-llama/llama-3.3-70b-instruct:free`, `gemini-2.0-flash`, `llama3.2`) |
| `DB_PATH` | No | `data/jarvis.db` | SQLite database path |
| `WORKSPACE_ROOT` | No | `data/workspace` | Sandboxed workspace root for file/code tools |
| `ENABLE_PYTHON_TOOL` | No | `true` | Enable `run_python` execution inside `WORKSPACE_ROOT` |
| `ENABLE_SHELL_TOOL` | No | `false` | Enable restricted `run_shell` tool (allowlisted commands only, disabled by default) |
| `ALLOWED_SHELL_COMMANDS` | No | `ls,cat,pwd,echo,date` | Comma-separated allowlist for `run_shell` |
| `ENABLE_VOICE` | No | `false` | Enable backend TTS/STT voice services |
| `DEBUG` | No | `false` | Enable debug logging |

### Free Online & Local Provider Examples (With Automatic Offline Fallback)

**Groq (Free Tier):**
```env
MODEL_PROVIDER=groq
API_KEY=your-groq-api-key
MODEL_NAME=llama-3.3-70b-versatile
```

**OpenRouter (`:free` Models):**
```env
MODEL_PROVIDER=openrouter
API_KEY=your-openrouter-api-key
MODEL_NAME=meta-llama/llama-3.3-70b-instruct:free
```

**Google Gemini (Free AI Studio Tier):**
```env
MODEL_PROVIDER=google
API_KEY=your-gemini-api-key
MODEL_NAME=gemini-2.0-flash
```

**OpenAI:**
```env
MODEL_PROVIDER=openai
API_KEY=your-openai-api-key
MODEL_NAME=gpt-4o-mini
```

**Ollama (Local):**
```env
MODEL_PROVIDER=ollama
BASE_URL=http://localhost:11434/v1
MODEL_NAME=llama3.2
```

---

## Run Commands

```bash
# Start API server (default)
python main.py

# Start API server with hot-reload
python main.py --reload

# Custom host/port
python main.py --host 127.0.0.1 --port 8000

# Interactive terminal mode
python main.py --mode terminal
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Service name, version, and status |
| `GET` | `/health` | Health check (`status`, `version`, `provider`, `model`, `timestamp`) |
| `POST` | `/chat` | Send a message and receive a response |
| `POST` | `/chat/stream` | Stream response tokens via Server-Sent Events (`text/event-stream`) |
| `GET` | `/tools` | List registered tools and parameter schemas |
| `POST` | `/tools/execute` | Execute a tool directly |
| `GET` | `/memory/conversations` | List stored conversations |
| `POST` | `/memory/conversations` | Create a new conversation |
| `GET` | `/memory/conversations/{id}` | Get conversation metadata and messages (`404` if missing) |
| `DELETE` | `/memory/conversations/{id}` | Delete a conversation |
| `GET` | `/memory/preferences` | Get all stored preferences |
| `POST` | `/memory/preferences` | Set a preference |
| `POST` | `/memory/search` | Semantic search over stored memories (when vector memory is enabled) |

### Example Requests

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What time is it?", "enable_tools": true}'
```

```bash
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "status"}'
```

---

## Architecture Overview

```
JARVIS/
├── app/
│   ├── api/                  # FastAPI factory, middleware, and routes (chat, health, memory, tools)
│   ├── agent/                # ReAct reasoning loop (engine.py) & tool executor (executor.py)
│   ├── llm/                  # BaseLLMProvider, OpenAIProvider, OfflineFallbackProvider, factory
│   ├── memory/               # Short-term deque buffer, Long-term SQLite, optional ChromaDB vector store
│   ├── tools/                # ToolRegistry, loader, workspace-confined system tools, engineering scaffold
│   ├── voice/                # Optional TTS (pyttsx3) & STT (Whisper)
│   ├── ui/                   # Rich interactive terminal UI
│   ├── models/               # Pydantic request/response schemas
│   ├── services/             # ChatService orchestration
│   ├── core/                 # Pydantic Settings config, exceptions, structured logging
│   └── utils/                # Helpers & input validators
├── frontend/                 # React + Vite + Tailwind + Three.js Neural Interface
├── tests/                    # Pytest suite
├── scripts/                  # Setup & launch scripts
├── main.py                   # CLI & server entry point
├── requirements.txt          # Backend Python dependencies
└── .env.example              # Safe environment variable template
```

---

## Running Tests

```bash
# Run full backend test suite
python -m pytest tests/ -v

# Run a specific test file
python -m pytest tests/test_tools.py -v
python -m pytest tests/test_memory.py -v
python -m pytest tests/test_api.py -v
python -m pytest tests/test_agent_and_llm.py -v
```

---

## License

MIT
