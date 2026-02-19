# ⚡ Task Orchestrator — LLM-Powered Task Orchestration System

AI-powered workflow extraction, prioritization, and execution pipeline built with **FastAPI**, **Celery**, **Semantic Kernel**, and **Azure OpenAI**.

## Architecture

```
User → FastAPI → Celery + Redis → Semantic Kernel → Azure OpenAI
                                         ↓
                                   SQLite Database
```

**Pipeline stages:**
1. **Extract** — LLM decomposes natural language into structured tasks
2. **Prioritize** — LLM scores and ranks tasks by urgency
3. **Execute** — Tasks run sequentially with real-time status updates

## Quick Start

### Prerequisites
- Python 3.10+
- Docker (for Redis)

### 1. Clone & Install

```bash
cd azure-granule
cp .env.example .env    # Mock LLM is enabled by default
pip install -e .
```

### 2. Start Redis

```bash
docker compose up -d
```

### 3. Start Celery Worker

```bash
celery -A app.celery_app worker --loglevel=info
```

### 4. Start FastAPI Server

```bash
uvicorn app.main:app --reload --port 8000
```

### 5. Open Dashboard

Navigate to **http://localhost:8000** in your browser.

## Using Azure OpenAI (Production)

Update your `.env`:

```env
USE_MOCK_LLM=false
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/workflows/` | Submit a new workflow |
| `GET` | `/api/workflows/` | List all workflows |
| `GET` | `/api/workflows/{id}` | Get workflow + tasks |
| `GET` | `/api/workflows/{id}/status` | Poll workflow status |
| `GET` | `/api/tasks/` | List all tasks |
| `GET` | `/api/tasks/{id}` | Get task details |
| `GET` | `/api/health` | Health check |

## Tech Stack

- **FastAPI** — High-performance async web framework
- **Celery** — Distributed task queue for async execution
- **Redis** — Message broker and result backend
- **Semantic Kernel** — AI orchestration SDK
- **Azure OpenAI** — GPT-4o for task intelligence
- **SQLAlchemy** — Async ORM with SQLite
- **Pydantic** — Data validation and serialization

## Project Structure

```
azure-granule/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py             # Settings (env vars)
│   ├── models.py             # SQLAlchemy ORM models
│   ├── schemas.py            # Pydantic schemas
│   ├── database.py           # DB engine & sessions
│   ├── celery_app.py         # Celery configuration
│   ├── kernel.py             # Semantic Kernel factory
│   ├── tasks.py              # Celery task definitions
│   ├── plugins/
│   │   ├── task_extraction.py    # LLM task extraction
│   │   └── task_prioritization.py # LLM task prioritization
│   ├── routers/
│   │   ├── workflows.py      # Workflow API endpoints
│   │   ├── tasks.py          # Task API endpoints
│   │   └── health.py         # Health check endpoint
│   └── static/
│       ├── index.html         # Dashboard UI
│       ├── styles.css         # Design system
│       └── app.js             # Frontend logic
├── tests/
├── pyproject.toml
├── docker-compose.yml
└── .env.example
```
