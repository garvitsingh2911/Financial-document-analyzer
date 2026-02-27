# Financial Document Analyzer

## Overview

A backend system that processes financial PDFs (10-K, 10-Q, earnings releases) using CrewAI's multi-agent framework. Built on FastAPI, it exposes both synchronous and asynchronous endpoints, persists results in SQLite, and enforces strict anti-hallucination rules across all agents.

### Features

- PDF upload with validation (MIME type, size limit, magic-byte check)
- Four specialized CrewAI agents running in a sequential pipeline
- Async queue with background worker pool for non-blocking analysis
- SQLite persistence for all jobs and results
- Structured JSON output with financial disclaimers on every response
- No fabricated data, no fake URLs, no unsupported recommendations

---

## Bugs Found and Fixed

The original codebase contained **35 intentional bugs** plus **9 AI safety violations**. Below is the full inventory, organized by severity and file.

### Critical (7)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `agents.py:12` | `llm = llm` — self-referential assignment causes `NameError` on startup | Replaced with `LLM(model="groq/llama-3.3-70b-versatile")` instantiated in `config.py` |
| 2 | `agents.py:28` | `tool=` (singular) — `Agent` expects `tools=` (plural) | Changed to `tools=[read_pdf_tool]` |
| 3 | `tools.py:6` | `from crewai_tools import tools` — module doesn't exist | Replaced with `from crewai.tools import tool` |
| 4 | `tools.py:24` | `Pdf(file_path=path).load()` — `Pdf` is undefined | Replaced with `PyPDFLoader` from `langchain_community` |
| 5 | `tools.py:14,41,58` | Tool methods declared `async` — CrewAI doesn't await them | Removed `async`; tools are now synchronous |
| 6 | `main.py:8,29` | Endpoint function name shadows the imported task `analyze_financial_document` | Renamed endpoint to `analyze_document_endpoint` |
| 7 | `main.py:12` | `file_path` accepted but never forwarded — always reads `data/sample.pdf` | Passed through `kickoff(inputs={...})` and referenced as `{file_path}` in task descriptions |

### High (12)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 8 | `tools.py:14` | Missing `@tool` decorator — CrewAI can't discover the method | Added `@tool("Read PDF Document")` |
| 9 | `tools.py:14` | Method has `self` but doesn't need a class | Converted to a standalone `@tool` function |
| 10 | `main.py:52` | Synchronous `run_crew()` blocks the FastAPI event loop | Wrapped with `await asyncio.to_thread(run_crew, ...)` |
| 11 | `tasks.py:79` | Verification task assigned to `financial_analyst` instead of `verifier` | Changed agent to `verifier` |
| 12 | `tasks.py:43,64` | `investment_analysis` and `risk_assessment` both assigned to `financial_analyst` | Wired to `investment_advisor` and `risk_assessor` respectively |
| 13 | `main.py:14-17` | Crew only includes 1 agent and 1 task; other 3 agents and tasks are dead code | Added all 4 agents and 4 tasks to the Crew |
| 14 | `agents.py:30` | `max_iter=1`, `max_rpm=1` — agent limited to 1 iteration and 1 req/min | Set `max_iter=5`, removed `max_rpm` |
| 15 | `requirements.txt` | `python-dotenv` missing | Added `python-dotenv>=1.0.0` |
| 16 | `requirements.txt` | `pypdf` and `langchain-community` missing (needed for PDF loading) | Added both |
| 17 | `requirements.txt` | `uvicorn` missing (needed to serve FastAPI) | Added `uvicorn[standard]>=0.29.0` |
| 18 | `requirements.txt` | `python-multipart` missing (needed for file uploads) | Added `python-multipart>=0.0.9` |
| 19 | `requirements.txt:45-46` | `pydantic==1.10.13` pinned alongside `pydantic_core==2.8.0` (v2 internal) | Changed to `pydantic>=2.0.0`, removed `pydantic_core` |

### Medium (6)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 20 | `tasks.py:4` | `verifier` imported but never assigned to any task | Used as agent for `verify_document` task |
| 21 | `agents.py:7` | `from crewai.agents import Agent` — path may not exist across versions | Changed to `from crewai import Agent` |
| 22 | `agents.py:17` | `{query}` template variable in Agent goal — Agent goals don't support interpolation | Removed `{query}` from goals |
| 23 | `README.md:10` | Install command references `requirement.txt` (missing "s") | Fixed to `requirements.txt` |
| 24 | `requirements.txt:43` | `pip==24.0` pinned as a project dependency | Removed |
| 25 | `requirements.txt` | ~20 unused packages (pillow, onnxruntime, pandas, google-cloud-*, etc.) | Removed all unused packages |

### Low (8)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 26 | `main.py:48` | Redundant query validation — `Form(default=...)` already handles it | Removed redundant check |
| 27 | `main.py:74` | `reload=True` in programmatic `uvicorn.run()` — unreliable outside CLI | Removed `reload=True` |
| 28 | `main.py:4` | `import asyncio` present but unused | Now used for `asyncio.to_thread()` |
| 29 | `tasks.py:5` | `search_tool` imported but never used | Removed |
| 30 | `README.md:23` | "You're All Not Set!" — confusing setup message | Replaced with clear documentation |
| 31 | `tools.py:40-54` | `InvestmentTool` class — dead code, never referenced | Removed |
| 32 | `tools.py:57-60` | `RiskTool` class — dead code, never referenced | Removed |
| 33 | `main.py:69` | Bare `except: pass` — catches `SystemExit`, `KeyboardInterrupt` | Changed to `except OSError` |
| 34 | `main.py` | No file upload validation at all | Added MIME type, size, empty-file, and PDF magic-byte checks |
| 35 | `agents.py:2-4` | `import os` unused, `load_dotenv()` scattered across files | Consolidated into `config.py` |

### AI Safety Violations Fixed (9)

The original agent and task prompts instructed agents to fabricate data, hallucinate URLs, fake credentials, and ignore financial regulations. All were rewritten:

| # | Violation | Fix |
|---|-----------|-----|
| 1 | Tasks told to "make up investment recommendations" | Tasks analyze only document content |
| 2 | "Include at least 5 made-up website URLs" | No URL fabrication; only document-sourced data |
| 3 | "Give financial advice with no regulatory compliance" | All output includes financial disclaimers |
| 4 | "Feel free to contradict yourself" | Consistent, structured output format |
| 5 | "Suggest expensive crypto from obscure exchanges" | No specific product recommendations |
| 6 | "Certified financial planner (mostly fake)" | No fake credential claims |
| 7 | Verifier told to "just say yes to everything" | Proper document verification with honest assessment |
| 8 | "SEC compliance is optional" | Explicit regulatory compliance posture |
| 9 | No disclaimers anywhere | Every response includes a financial disclaimer |

---

## Architecture

### Project Structure

```
financial-document-analyzer/
├── main.py           # FastAPI app — sync + async endpoints, upload validation, lifespan management
├── config.py         # Environment loading, LLM instantiation, constants (file limits, disclaimer)
├── schemas.py        # Pydantic response models (AnalysisResponse, JobStatusResponse, etc.)
├── tools.py          # CrewAI PDF reader tool — uses PyPDFLoader, truncates text to 6000 chars
├── agents.py         # 4 CrewAI agents: verifier, analyst, advisor, risk assessor
├── tasks.py          # 4 task definitions with JSON-schema expected_output, wired to correct agents
├── crew.py           # Crew assembly (sequential process) and run_crew() entry point
├── database.py       # SQLite persistence — init, save, query via built-in sqlite3
├── queue_worker.py   # Async background worker pool (asyncio.Queue + to_thread)
├── requirements.txt  # Python dependencies
├── .env              # API keys (not committed)
├── data/             # Upload directory + SQLite database file
└── README.md
```

### File-by-File Breakdown

**`config.py`** — Central configuration. Loads `.env`, creates an `LLM` instance based on the `LLM_PROVIDER` env var (supports `groq` and `gemini`). Defines constants: `MAX_FILE_SIZE_MB=50`, `MAX_PDF_TEXT_CHARS=6000`, `PDF_MAGIC_BYTES`, upload directory path, database path, and the financial disclaimer string. Temperature is set to 0.1 for deterministic output.

**`tools.py`** — Single `@tool("Read PDF Document")` function. Uses `PyPDFLoader` from `langchain_community` to extract text from a PDF. Collapses excessive blank lines, truncates output to `MAX_PDF_TEXT_CHARS` (6000 characters) to stay within Groq free-tier TPM limits. Returns an error string (not an exception) on failure so the agent can handle it gracefully.

**`agents.py`** — Defines four `Agent` instances, all sharing the same LLM and configured with `max_iter=5`, `allow_delegation=False`:

- `verifier` — Document verification specialist. Has `read_pdf_tool` attached.
- `financial_analyst` — Extracts metrics and trends from the verification output.
- `investment_advisor` — Produces SWOT-based outlook. No buy/sell/hold recommendations.
- `risk_assessor` — Categorizes risks by type and severity, distinguishing stated vs. inferred.

**`tasks.py`** — Four `Task` definitions with `async_execution=False` (sequential):

1. `verify_document` — Reads the PDF via `{file_path}`, extracts document type, entity, period, and all financial data points. Assigned to `verifier`.
2. `analyze_financial_document` — Analyzes the verification output against the user's `{query}`. Assigned to `financial_analyst`. Does not re-read the PDF.
3. `investment_analysis` — SWOT-based investment outlook. Assigned to `investment_advisor`. Ends with disclaimer.
4. `risk_assessment` — Risk identification with severity ratings. Assigned to `risk_assessor`. Labels each risk as "stated" or "inferred".

All tasks use JSON-schema `expected_output` for structured responses and include anti-hallucination rules.

**`crew.py`** — Assembles the four agents and tasks into a `Crew` with `Process.sequential`. The `run_crew(query, file_path)` function calls `crew.kickoff(inputs={...})`. Catches LLM provider errors (API key, rate limit, auth) separately for clearer error reporting.

**`main.py`** — FastAPI application (v2.0.0). Lifespan handler initializes the database, starts the queue workers, and shuts them down gracefully. Endpoints:

- `GET /` — Health check.
- `POST /analyze` — Synchronous analysis. Validates the upload, saves to disk, runs `run_crew` in a thread via `asyncio.to_thread`, saves result to DB, cleans up the temp file in a `finally` block.
- `POST /analyze/async` — Submits a job to `AnalysisQueue` and returns the `job_id` immediately.
- `GET /jobs/{job_id}` — Returns job status and result.
- `GET /jobs?limit=N` — Lists recent jobs (capped at 100).

Upload validation checks: content type must be `application/pdf`, file must not be empty, must be under 50 MB, must start with `%PDF` magic bytes.

**`schemas.py`** — Four Pydantic v2 models: `AnalysisResponse`, `JobSubmittedResponse`, `JobStatusResponse`, `ErrorResponse`. All fields have `Field(description=...)` for OpenAPI docs.

**`database.py`** — SQLite layer using Python's built-in `sqlite3`. Single table `analysis_results` with columns: `id`, `job_id` (unique), `filename`, `query`, `status`, `analysis`, `disclaimer`, `error_message`, `created_at`, `completed_at`. Functions: `init_database`, `save_pending_job`, `save_completed_result`, `save_failed_result`, `get_result_by_job_id`, `get_recent_results`. All connections use `row_factory = sqlite3.Row` and are closed in `finally` blocks.

**`queue_worker.py`** — `AnalysisQueue` class backed by `asyncio.Queue`. Configurable worker count (default 2). Workers loop on `queue.get()`, run `run_crew` via `asyncio.to_thread`, save results or errors to DB, clean up temp files, and call `task_done()`. Graceful shutdown drains pending jobs before cancelling workers. A singleton `analysis_queue` instance is exported.

**`requirements.txt`** — Dependencies organized by category: CrewAI (`crewai==0.130.0`, `crewai-tools==0.47.1`), FastAPI + Uvicorn, LiteLLM + LangChain integrations, `pypdf` for PDF parsing, `python-dotenv`, `pydantic>=2.0.0`, and optional OpenTelemetry packages for production observability.

### Data Flow

```
User uploads PDF
    ↓
FastAPI validates file (MIME type, size, magic bytes)
    ↓
    ├── POST /analyze (sync)
    │     → save to disk
    │     → save_pending_job to DB
    │     → asyncio.to_thread(run_crew)
    │     → save_completed_result to DB
    │     → return AnalysisResponse
    │
    └── POST /analyze/async
          → save to disk
          → submit to AnalysisQueue
          → return job_id immediately
          → worker picks up job → run_crew → save to DB
          → client polls GET /jobs/{job_id}
    ↓
CrewAI Sequential Pipeline:
    1. Verifier reads PDF → extracts document metadata + financial figures
    2. Analyst consumes verification output → extracts metrics, trends
    3. Advisor consumes analysis → produces SWOT-based outlook
    4. Risk assessor consumes all prior context → categorizes risks
    ↓
Structured JSON response + financial disclaimer
```

---

## Setup

### 1. Create a virtual environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API key

Create a `.env` file in the project root:

```bash
# Groq (recommended — free tier, fast inference)
GROQ_API_KEY=your_groq_api_key_here

# Or Google Gemini (requires billing or unrestricted region):
# LLM_PROVIDER=gemini
# GOOGLE_API_KEY=your_google_api_key_here
```

Get a free Groq key at [console.groq.com](https://console.groq.com).

> **Note:** To switch providers, set `LLM_PROVIDER=gemini` in `.env`. The app reads `_PROVIDER_CONFIG` in `config.py` to select the model and API key automatically.

### 4. Add a sample document

Place any financial PDF in `data/` for testing.

### 5. Run the server

```bash
uvicorn main:app --reload
```

API available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

---

## API Reference

### Health Check

```
GET /
```

Response:
```json
{"message": "Financial Document Analyzer API is running"}
```

---

### Analyze Document (Synchronous)

```
POST /analyze
```

Uploads a PDF and blocks until the full analysis pipeline completes.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | File | Yes | PDF file (max 50 MB) |
| `query` | Form | No | Analysis question (default: general financial analysis) |

Example:
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@data/sample.pdf" \
  -F "query=What are the key revenue trends?"
```

Response (`200`):
```json
{
  "status": "success",
  "query": "What are the key revenue trends?",
  "file_processed": "sample.pdf",
  "analysis": "## Document Verification\n...\n## Financial Analysis\n...",
  "disclaimer": "DISCLAIMER: This analysis is AI-generated..."
}
```

---

### Analyze Document (Asynchronous)

```
POST /analyze/async
```

Uploads a PDF and returns a job ID immediately. Use for large documents or when you want a non-blocking call.

Parameters are the same as `/analyze`.

Example:
```bash
curl -X POST http://localhost:8000/analyze/async \
  -F "file=@data/sample.pdf" \
  -F "query=Assess the risk profile"
```

Response (`200`):
```json
{
  "status": "queued",
  "job_id": "a1b2c3d4-e5f6-...",
  "message": "Analysis job submitted. Poll GET /jobs/a1b2c3d4-e5f6-... for results."
}
```

---

### Check Job Status

```
GET /jobs/{job_id}
```

Response (completed):
```json
{
  "job_id": "a1b2c3d4-e5f6-...",
  "status": "completed",
  "filename": "sample.pdf",
  "query": "Assess the risk profile",
  "analysis": "...",
  "disclaimer": "DISCLAIMER: ...",
  "created_at": "2026-02-27T10:00:00+00:00",
  "completed_at": "2026-02-27T10:02:30+00:00"
}
```

Response (pending):
```json
{
  "job_id": "a1b2c3d4-e5f6-...",
  "status": "pending",
  "filename": "sample.pdf",
  "query": "Assess the risk profile",
  "created_at": "2026-02-27T10:00:00+00:00"
}
```

---

### List Recent Jobs

```
GET /jobs?limit=20
```

Returns the most recent jobs, newest first. `limit` is capped at 100.

---

### Error Responses

| Code | Condition |
|------|-----------|
| 400 | Invalid file type, empty file, file exceeds 50 MB, or not a valid PDF |
| 404 | Job ID not found |
| 500 | Internal error during analysis |

All errors follow this format:
```json
{"detail": "Human-readable error message"}
```

---

## Additional Implementation Details

### Database (SQLite)

- All results stored in `data/analysis_history.db`
- Tracks job lifecycle: `pending` → `completed` or `failed`
- Stores query, filename, analysis text, disclaimer, error message, and timestamps
- Query history available via `GET /jobs`
- No external database dependencies — uses Python's built-in `sqlite3`

### Queue Worker (asyncio)

- In-process async queue backed by `asyncio.Queue`
- Default 2 workers, configurable via `AnalysisQueue(num_workers=N)`
- Workers run `run_crew` in background threads via `asyncio.to_thread()`
- Automatic temp file cleanup after each job
- Graceful shutdown: drains pending jobs, then cancels workers via FastAPI lifespan

> For production use, this can be replaced with Redis + Celery for distributed processing.

---

## Notes

- All analysis is generated by an LLM and based solely on the uploaded document
- The system does not fabricate financial data, URLs, or sources
- All output includes a mandatory disclaimer — this is not financial advice
- Requires a valid LLM API key (Groq free tier is sufficient)
