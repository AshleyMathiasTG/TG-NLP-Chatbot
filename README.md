# TG Data Chatbot

A natural-language data assistant that answers questions from **your PostgreSQL database** (SQL, tables, charts) or from **uploaded documents** (PDF/DOCX via RAG). Built with **FastAPI**, **LangGraph**, **React**, **Qdrant**, and **OpenAI**.

The default database is **Rosendin Electric** — 37 tables covering projects, employees, safety, materials, equipment, RFIs, and more.

**→ New here? Jump to [How to start the application](#how-to-start-the-application).**

## Features

| Capability | Description |
|------------|-------------|
| **Database mode** | NL → SQL → results, charts, and follow-up suggestions |
| **Documents (RAG) mode** | Upload PDF/DOCX; Qdrant retrieval + **bge-reranker-v2-m3** ONNX reranking |
| **Session memory** | Redis Agent Memory for multi-turn context (optional) |
| **Charts** | Auto-generated bar/line/pie charts from query results |
| **Multilingual** | English and Arabic response preferences |
| **Voice input** | Audio transcription (OpenAI Whisper) |
| **Export** | Download query results as CSV or Excel |
| **SQL security** | Read-only validation, schema checks, injection guards |

## Architecture

```mermaid
flowchart TD
  U[User] --> M[memory_retrieval]
  M -->|use_rag=false| S[schema_fetch → NL→SQL → execute → chart → reply]
  M -->|use_rag=true| R[rag_retrieval → rag_answer]
  S --> MU[memory_upsert]
  R --> MU
```

- **Backend**: FastAPI + LangGraph workflow (`backend/app/langgraph_workflow.py`)
- **Vector store**: Qdrant (local file storage or remote server)
- **Embeddings**: OpenAI `text-embedding-3-small`
- **Frontend**: React chat UI with mode toggle and document sidebar

## Project structure

```
nl-sql-chatbot/
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── config.js
│       └── components/
│           ├── ChatPanel.jsx       # Chat + Database / Documents toggle
│           ├── DocumentsSection.jsx # PDF/DOCX upload & list
│           ├── Message.jsx         # SQL, charts, RAG sources
│           └── Sidebar.jsx
├── backend/
│   ├── app/
│   │   ├── main.py                 # API endpoints
│   │   ├── config.py
│   │   ├── langgraph_workflow.py   # SQL vs RAG routing
│   │   ├── qdrant_rag.py           # Ingest & search
│   │   ├── rag_reranker.py         # bge-reranker-v2-m3 ONNX (CPU)
│   │   ├── document_processor.py   # PDF/DOCX extract & chunk
│   │   ├── redis_memory.py         # Redis Agent Memory
│   │   └── relationships.py
│   ├── nodes/
│   │   ├── rag_nodes.py            # RAG retrieval & answer
│   │   ├── llm_nodes.py
│   │   ├── sql_validator.py
│   │   └── ...
│   ├── data/
│   │   ├── rag_catalog.json        # Uploaded document metadata
│   │   └── qdrant_storage/         # Local Qdrant (if QDRANT_LOCAL_PATH set)
│   ├── requirements.txt
│   └── env_example.txt
└── README.md
```

## Prerequisites

- Python 3.10+
- Node.js 16+
- PostgreSQL 14+ (local or remote)
- OpenAI API key
- **Optional**: Redis Agent Memory credentials
- **Optional**: Qdrant server (`docker run -p 6333:6333 qdrant/qdrant`) — or use **local file storage** (default, no Docker)

## Installation

### Backend

```bash
cd backend
pip install -r requirements.txt
cp env_example.txt .env
# Edit .env with your DB, OpenAI, Redis, and Qdrant settings
```

### Frontend

```bash
cd frontend
npm install
```

Create `frontend/.env` (optional):

```env
REACT_APP_API_URL=http://localhost:8001
REACT_APP_APP_NAME=TG Data Chatbot
PORT=3001
```

## Configuration (`.env`)

```env
# PostgreSQL — Rosendin Electric (required for Database mode)
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_NAME=rosendin_electric

# OpenAI (required for LLM + RAG embeddings)
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-3.5-turbo

# Qdrant / RAG — local storage (recommended for dev; no Docker)
QDRANT_COLLECTION=tg_chatbot_docs
QDRANT_LOCAL_PATH=./data/qdrant_storage
# Or remote Qdrant:
# QDRANT_URL=http://localhost:6333

QDRANT_EMBEDDING_MODEL=text-embedding-3-small
QDRANT_TOP_K=5
RAG_CHUNK_SIZE=1000
RAG_CHUNK_OVERLAP=150

# Reranker (retrieve 20 chunks, rerank to TOP_K with bge-reranker-v2-m3 ONNX)
RAG_RERANK_ENABLED=true
RAG_RERANK_FETCH_K=20
RAG_RERANK_MAX_LENGTH=512
RAG_RERANK_THREADS=0

# Redis Agent Memory (optional)
REDIS_AGENT_MEMORY_HOST=https://your-region.memory.redis.io
REDIS_AGENT_MEMORY_API_KEY=your_key
REDIS_AGENT_MEMORY_STORE_ID=your_store_id
REDIS_AGENT_MEMORY_TTL_HOURS=24
```

## How to start the application

Follow these steps every time you want to run TG Data Chatbot locally. You need **two terminals** (backend + frontend).

### Before you start (checklist)

| Requirement | Required for | Notes |
|-------------|--------------|--------|
| Python 3.10+ | Backend | `python --version` |
| Node.js 16+ | Frontend | `node --version` |
| PostgreSQL reachable | **Database** mode | `DB_*` in `backend/.env` |
| OpenAI API key | LLM + RAG embeddings | `OPENAI_API_KEY` in `backend/.env` |
| Qdrant local path or server | **Documents (RAG)** mode | Default: `./data/qdrant_storage` (no Docker) |
| Redis Agent Memory | Multi-turn memory (optional) | App works without it |

### First-time setup (once per machine)

**1. Clone or open the project**

```text
cd "C:\path\to\nl-sql-chatbot"
```

**2. Backend dependencies and environment**

```powershell
cd backend
pip install -r requirements.txt
```

Copy the environment template and edit it with your real values:

```powershell
copy env_example.txt .env
notepad .env
```

Minimum settings to run:

- `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` — for Database mode  
- `OPENAI_API_KEY` — for chat and document embeddings  
- `QDRANT_LOCAL_PATH=./data/qdrant_storage` — for RAG (recommended; no Docker)

**3. Frontend dependencies and environment**

```powershell
cd ..\frontend
npm install
```

Create `frontend/.env` (or copy from example below):

```env
REACT_APP_API_URL=http://localhost:8001
REACT_APP_APP_NAME=TG Data Chatbot
PORT=3001
```

> Reranker settings (`RAG_RERANK_*`) belong in **`backend/.env` only**, not the frontend.

**4. Optional — extra database seed data**

```powershell
cd ..\backend
python seed_more_data.py
```

**5. Optional — first RAG query downloads the reranker**

The first document question may take longer while **bge-reranker-v2-m3** ONNX weights download into `backend/data/reranker_models/` (~2 GB, one-time).

---

### Start the app (every session)

#### Step 1 — Stop old instances (recommended)

If you restarted before or see odd errors (404 on upload, “storage folder already accessed”), free port **8001**:

```powershell
# See what is using port 8001
netstat -ano | findstr ":8001"

# Stop the Python process (replace PID with the LISTENING pid from netstat)
Stop-Process -Id <PID> -Force
```

Only **one** backend process should use port **8001**.

#### Step 2 — Start the backend (Terminal 1)

```powershell
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Wait until you see:

```text
Application startup complete.
```

| URL | Purpose |
|-----|---------|
| http://127.0.0.1:8001/health | Health check |
| http://127.0.0.1:8001/docs | Swagger API docs |

Quick check (PowerShell):

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

Expected: `status: healthy`

#### Step 3 — Start the frontend (Terminal 2)

```powershell
cd frontend
$env:PORT = "3001"
npm start
```

Wait until:

```text
Compiled successfully!
Local: http://localhost:3001
```

#### Step 4 — Open the app

1. Browser: **http://localhost:3001**  
2. Log in (demo login screen).  
3. Choose language if prompted.

---

### Verify everything works

**Backend**

```powershell
# Health
Invoke-RestMethod http://127.0.0.1:8001/health

# RAG status (documents + reranking flag)
Invoke-RestMethod http://127.0.0.1:8001/api/rag/documents
```

You should see `rag_enabled: True` and `reranking_enabled: True` when configured.

**UI smoke test**

| Step | Action | Expected |
|------|--------|----------|
| 1 | Sidebar → **Upload document** → PDF or DOCX | Green success message; file in list |
| 2 | Chat → **Documents (RAG)** → ask about the file | Answer + “From documents” + sources |
| 3 | Chat → **Database** → e.g. “How many plants?” | SQL + table/chart if applicable |
| 4 | Sidebar | **“Reranking on”** badge when reranker is enabled |

---

### Stop the application

In each terminal where the server is running, press **Ctrl+C**.

- Stopping the backend also releases the Qdrant local lock on `data/qdrant_storage`.  
- Do not run two backends pointing at the same `QDRANT_LOCAL_PATH`.

---

### Ports and URLs (reference)

| Service | Port | URL |
|---------|------|-----|
| Frontend (React) | 3001 | http://localhost:3001 |
| Backend (FastAPI) | 8001 | http://localhost:8001 |

The frontend calls the API using `REACT_APP_API_URL` in `frontend/.env` (default `http://localhost:8001`).

---

### Common startup problems

| Symptom | Fix |
|---------|-----|
| Upload returns **404** | Restart backend; ensure only one process on port 8001 |
| `Storage folder ... already accessed` | Stop duplicate backend instances |
| Frontend cannot reach API | Check `REACT_APP_API_URL=http://localhost:8001` and that backend is running |
| RAG “not configured” | Set `OPENAI_API_KEY` and `QDRANT_LOCAL_PATH` in `backend/.env` |
| First RAG question very slow | Normal while ONNX reranker model downloads once |
| Database errors | Verify PostgreSQL host/credentials and network access to `DB_HOST`; run `python migrations/init_db.py` |

---

## Using the app

### Database mode (default)

1. Open chat; leave **Database** selected above the input.
2. Ask in plain language, e.g. *“Show total production by plant”*.
3. View reply, SQL (optional), table, and chart when applicable.

### Documents (RAG) mode

1. In the sidebar, click **Upload document** and choose a **PDF** or **DOCX** (max 20MB).
2. Switch chat to **Documents (RAG)**.
3. Ask questions about the uploaded file only.

**Example questions** (after uploading an FSD/spec document):

- *What is process FIN_ISD_097 about?*
- *Which SAP program handles FX rate integration?*
- *List the currency codes extracted to SCM DataHub.*

**Sources display**: One file may be split into many chunks for search; the UI shows **one line per document** (e.g. `FSD.docx · 5 passages · 64% match`), not duplicate filenames.

## API reference

### Chat

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/chat` | Send message. Body: `session_id`, `text`, `preferred_language`, **`use_rag`** (`true` = documents, `false` = database) |
| `POST` | `/api/new_session` | New session + greeting |
| `GET` | `/api/sessions` | List sessions |
| `GET` | `/api/sessions/{id}/messages` | Session history |
| `DELETE` | `/api/sessions/{id}` | Delete session |

**Chat response** (extra fields in RAG mode):

```json
{
  "session_id": "...",
  "reply": "...",
  "sql": "",
  "chart": null,
  "answer_source": "rag",
  "rag_sources": [
    { "filename": "FSD.docx", "document_id": "...", "score": 0.64, "passage_count": 5 }
  ]
}
```

### RAG documents

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/rag/documents` | List uploads + `rag_enabled` + `reranking_enabled` |
| `POST` | `/api/rag/upload` | Multipart file upload (`file`) |
| `DELETE` | `/api/rag/documents/{document_id}` | Remove document and vectors |

### Utilities

- `GET /health` — Health check  
- `GET /api/accuracy` — Metrics  
- `POST /api/transcribe` — Voice to text  
- `POST /api/download/csv` · `/api/download/excel` — Export results  

### Example: RAG chat

```bash
curl -X POST http://localhost:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your-session-id",
    "text": "Where does the Palazzo FX rate file come from?",
    "use_rag": true
  }'
```

### Example: upload document

```bash
curl -X POST http://localhost:8001/api/rag/upload \
  -F "file=@/path/to/FSD.docx"
```

## Database setup (Rosendin Electric)

The app uses **PostgreSQL** with a 37-table electrical-construction schema (regions, projects, employees, safety, materials, equipment, RFIs, etc.).

### One-shot setup (recommended)

From the project root, in PowerShell:

```powershell
.\setup.ps1
```

This creates `.venv`, installs all backend requirements, then runs the interactive Postgres setup (asks for your `postgres` password, creates the `rosendin_electric` database, writes `backend/.env`, and loads schema + seed data).

### Step-by-step (manual)

```powershell
# 1. Create venv and install deps
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# 2. Create database + load schema + seed
cd backend
python migrations\setup_postgres.py
# (prompts for postgres password, writes DB_* to .env)

# 3. Sanity check
python test_db.py
```

### Running parts of the setup

```powershell
# Re-generate seed SQL from your script
python migrations\generate_rosendin_seed.py

# Schema only (no data)
python migrations\init_db.py --schema-only

# Seed only (assumes schema exists)
python migrations\init_db.py --seed-only

# Create a dedicated app user instead of using 'postgres'
python migrations\setup_postgres.py --app-user rosendin_app
```

### Portable PostgreSQL (no admin needed)

This setup is already in place at `C:\Users\AshleyMathias\PostgresPortable` and uses **port 5433** (not the default 5432). The server is **not a Windows service** — it must be started after each reboot:

```powershell
# From project root
.\start_postgres.ps1
```

Connection details (already in `backend/.env`):

| Setting | Value |
|---------|-------|
| Host | `localhost` |
| Port | `5433` |
| User | `postgres` |
| Password | *(set in `backend/.env` — never commit)* |
| Database | `rosendin_electric` |

To stop the server:

```powershell
& 'C:\Users\AshleyMathias\PostgresPortable\pgsql\bin\pg_ctl.exe' -D 'C:\Users\AshleyMathias\PostgresPortable\data' stop
```

### How to find or reset your Postgres password

You set this **once during PostgreSQL installation** (EnterpriseDB Windows installer asks for it). Options if you don't remember it:

1. **Check pgAdmin** — if you set it up, it has the password saved.
2. **Reset via `pg_hba.conf`** (admin PowerShell):
   ```powershell
   # 1. Open the config file
   notepad "C:\Program Files\PostgreSQL\16\data\pg_hba.conf"
   # 2. Change the line for 'host all all 127.0.0.1/32 scram-sha-256'
   #    -> set the last column to 'trust' (no password) temporarily
   # 3. Restart service
   Restart-Service postgresql-x64-16
   # 4. Set a new password
   & "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "ALTER USER postgres WITH PASSWORD 'NewStrongPassword';"
   # 5. Change pg_hba.conf back to 'scram-sha-256' and restart again
   ```
3. **Reinstall PostgreSQL** with a fresh password (last resort).

After you know the password, run `setup.ps1` (or `setup_postgres.py`) — it will store it in `backend/.env`.

## Troubleshooting

| Issue | What to try |
|-------|-------------|
| Upload does nothing / 404 | Restart backend; confirm only one uvicorn on port 8001 |
| `QdrantClient has no attribute search` | Update code / restart (uses `query_points` on qdrant-client 1.10+) |
| RAG “not configured” | Set `OPENAI_API_KEY` and `QDRANT_LOCAL_PATH` or `QDRANT_URL` |
| Storage folder already accessed | Stop duplicate backend instances using the same `QDRANT_LOCAL_PATH` |
| Database errors | Check `DB_*` in `.env` and PostgreSQL connectivity; run `init_db.py` if tables are missing |
| Many duplicate sources | Fixed in UI — one row per file with passage count |

## Security notes

- SQL path: SELECT-only, validated tables/columns, sanitized inputs  
- Do not commit `.env` or real API keys  
- RAG answers only from uploaded chunks in Documents mode  

## Tech stack

- **Backend**: FastAPI, LangGraph, LangChain OpenAI, psycopg2, pandas, matplotlib, qdrant-client, pypdf, python-docx  
- **Frontend**: React  
- **Vector DB**: Qdrant (local or server)  
- **Memory**: Redis Agent Memory (optional)  

---

**TG Data Chatbot** — natural language over your database and your documents.
