# JARVIS — Intelligent AI Assistant

```
     ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
     ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
     ██║███████║██████╔╝██║   ██║██║███████╗
██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
 ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
```

A production-quality, modular AI assistant with conversational intelligence, tool execution, persistent memory, and an optional voice interface.

---

## Quick Start

```bash
# 1. Clone / navigate to JARVIS directory
cd JARVIS

# 2. Run setup
chmod +x scripts/setup.sh && ./scripts/setup.sh

# 3. Add your API key
nano .env   # set API_KEY=sk-your-key-here

# 4. Start the API server
source .venv/bin/activate
python main.py

# 5. Open the docs
open http://localhost:8000/docs
```

**Or use the terminal interface:**
```bash
python main.py --mode terminal
```

---

## Setup (Manual)

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\Scripts\activate.bat    # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env — set at minimum:
#   API_KEY=sk-...
#   MODEL_NAME=gpt-4o-mini

# 4. Create data directories
mkdir -p data logs data/workspace

# 5. Run
python main.py
```

---

## Required Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `API_KEY` | **Yes** | — | Your OpenAI (or compatible) API key |
| `MODEL_PROVIDER` | No | `openai` | Provider: `openai`, `ollama`, `custom` |
| `BASE_URL` | No | OpenAI | Override for local models (Ollama etc.) |
| `MODEL_NAME` | No | `gpt-4o-mini` | Model identifier |
| `DB_PATH` | No | `data/jarvis.db` | SQLite database path |
| `ENABLE_VOICE` | No | `false` | Enable voice I/O |
| `ENABLE_SHELL_TOOL` | No | `false` | Allow shell commands (risky) |
| `DEBUG` | No | `false` | Enable debug logging |

See `.env.example` for the full list.

---

## Run Commands

```bash
# Start API server (default)
python main.py

# Start API server with hot-reload (development)
python main.py --reload

# Custom host/port
python main.py --host 0.0.0.0 --port 9000

# Interactive terminal
python main.py --mode terminal

# Run tests
python -m pytest tests/ -v

# Use scripts
./scripts/start.sh        # API server
./scripts/terminal.sh     # Terminal UI
./scripts/test.sh         # Tests
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Welcome / status |
| GET | `/health` | Health check |
| POST | `/chat` | Send a message |
| POST | `/chat/stream` | Streaming response (SSE) |
| GET | `/tools` | List available tools |
| POST | `/tools/execute` | Execute a tool directly |
| GET | `/memory/conversations` | List conversations |
| GET | `/memory/conversations/{id}` | Get conversation + messages |
| DELETE | `/memory/conversations/{id}` | Delete conversation |
| GET | `/memory/preferences` | Get user preferences |
| POST | `/memory/preferences` | Set a preference |
| POST | `/memory/search` | Semantic search (if vector enabled) |

### Chat Example

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What time is it and list my files?",
    "enable_tools": true
  }'
```

### Streaming Example

```bash
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Tell me about quantum computing", "stream": true}'
```

---

## Architecture Overview

```
JARVIS/
├── app/
│   ├── api/              # FastAPI routes + middleware
│   │   └── routes/       # chat, memory, tools, health
│   ├── agent/            # ReAct reasoning loop + tool executor
│   ├── llm/              # LLM abstraction (OpenAI-compatible)
│   ├── memory/           # Short-term (buffer) + Long-term (SQLite) + Vector
│   ├── tools/            # Tool registry + all tool implementations
│   │   ├── system_tools/ # get_time, list_files, read_file, write_file, run_python
│   │   └── engineering_tools/ # Scaffold for CAD, automation, simulation
│   ├── voice/            # TTS (pyttsx3) + STT (Whisper)
│   ├── ui/               # Terminal interface
│   ├── models/           # Pydantic data models
│   ├── services/         # Orchestration services
│   ├── core/             # Config, logging, exceptions
│   └── utils/            # Helpers, validators
├── data/                 # SQLite DB + workspace files
├── logs/                 # Application logs
├── tests/                # Pytest test suite
├── scripts/              # Setup and startup scripts
├── main.py               # Entry point
├── requirements.txt
└── .env.example
```

### Agent Loop (ReAct Pattern)

```
User Message
    ↓
Build Context (system prompt + conversation history)
    ↓
Call LLM (with tool schemas)
    ↓
Tool calls? ──No──→ Return final response
    ↓ Yes
Execute tools (parallel)
    ↓
Feed tool results back to LLM
    ↓
Repeat (max 8 iterations)
```

### Memory Architecture

- **Short-term**: In-process deque (sliding window, configurable size)
- **Long-term**: SQLite — stores all conversations, messages, preferences
- **Vector** (optional): ChromaDB for semantic search over past conversations

---

## Terminal UI Commands

```
/new          Start a new conversation
/history      Show recent conversations
/tools        List available tools
/clear        Clear screen
/voice        Toggle voice input/output
/help         Show help
/quit         Exit
```

---

## Using Local Models (Ollama)

```bash
# Install Ollama and pull a model
ollama pull llama3.2

# Configure .env
BASE_URL=http://localhost:11434/v1
API_KEY=ollama
MODEL_NAME=llama3.2
MODEL_PROVIDER=ollama
```

---

## How to Add a New Tool

1. Create `app/tools/system_tools/my_tool.py`:

```python
from app.tools.base import BaseTool
from typing import Any, Dict

class MyTool(BaseTool):
    name = "my_tool"
    description = "Does something useful."
    parameters_schema = {
        "type": "object",
        "properties": {
            "input": {"type": "string", "description": "Input value."}
        },
        "required": ["input"]
    }

    async def execute(self, input: str, **kwargs: Any) -> Dict[str, Any]:
        return {"result": f"Processed: {input}"}
```

2. Register it in `app/tools/loader.py`:

```python
from app.tools.system_tools.my_tool import MyTool
registry.register(MyTool())
```

That's it. JARVIS will automatically expose it to the LLM.

---

## Optional Features

| Feature | How to Enable |
|---|---|
| Voice I/O | Set `ENABLE_VOICE=true`, install `pyttsx3` |
| Speech-to-Text | Set `STT_ENGINE=whisper`, install `openai-whisper` |
| Vector Memory | Set `ENABLE_VECTOR_MEMORY=true`, install `chromadb` |
| Shell Tool | Set `ENABLE_SHELL_TOOL=true` (⚠️ security risk) |
| Streaming | Set `ENABLE_STREAMING=true` (default on) |

---

## Upgrade Suggestions

1. **Multi-agent support** — Spawn sub-agents for parallel tasks
2. **Web search tool** — Add DuckDuckGo/Tavily search
3. **Code interpreter** — Enhanced sandboxed Python execution
4. **REST client tool** — Allow JARVIS to call external APIs
5. **Wake word** — Implement `WakeWordDetector` with pvporcupine
6. **Task scheduler** — Cron-based scheduled tasks via APScheduler
7. **Web UI** — React/Next.js frontend with streaming support
8. **Auth** — Add JWT authentication to the API
9. **Docker** — Containerise with docker-compose (API + Ollama)
10. **Plugins** — Dynamic tool loading from Python packages

---

## Running Tests

```bash
# All tests
pytest tests/ -v

# Specific module
pytest tests/test_tools.py -v
pytest tests/test_memory.py -v
pytest tests/test_api.py -v

# With coverage
pip install pytest-cov
pytest tests/ --cov=app --cov-report=html
```

---

## License

MIT — build something great.
