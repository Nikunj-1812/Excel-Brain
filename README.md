# ExcelBrain

ExcelBrain is an AI-assisted spreadsheet analysis platform. Upload a CSV or Excel workbook, run it through an automated cleaning and analysis pipeline, review charts and insights, and ask follow-up questions about the data in natural language.

The repository contains:

- **FastAPI backend** in `app/`: file upload, background processing, cleaning, analysis, chart selection, insights, Q&A, integrations, and governance APIs.
- **Next.js frontend** in `frontend/`: upload flow, processing pipeline, dashboards, data previews, and natural-language analysis UI.
- **Supabase migrations** in `supabase/migrations/`: database tables, indexes, storage buckets, and Business OS schema.
- **Tests** in `tests/`: pipeline, API, sandbox, and Business OS coverage.

## Features

- CSV, XLS, and XLSX uploads
- Automatic sheet-type detection
- Data cleaning with cleaning logs and undo support
- Statistical summaries, trends, outlier detection, and correlations
- Automatic chart recommendations
- AI-generated business insights
- Natural-language Q&A over cleaned spreadsheet data
- Model routing and fallback across Google, Groq, OpenRouter, and Mistral
- Supabase database and private storage integration
- Business, content, email, WhatsApp, analytics, and system API modules

## Prerequisites

- Python 3.10 or newer
- Node.js 20.9 or newer
- A Supabase project
- At least one configured LLM provider for AI-powered processing

## Setup

### 1. Configure environment variables

Copy `.env.example` to `.env` at the repository root and fill in the required values:

```powershell
Copy-Item .env.example .env
```

At minimum, configure:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- At least one of `GOOGLE_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `MISTRAL_API_KEY`

For the frontend, create `frontend/.env.local` with:

```env
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Never expose `SUPABASE_SERVICE_ROLE_KEY` or provider API keys in frontend environment variables.

### 2. Apply the Supabase schema

Run the SQL files in `supabase/migrations/` in order using the Supabase SQL Editor or your preferred Supabase migration workflow. The initial migration creates the application tables and the `raw-sheets` and `cleaned-sheets` storage buckets.

### 3. Install backend dependencies

The repository currently does not include a Python dependency manifest. Create or activate a virtual environment, then install the packages used by the backend:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install fastapi uvicorn python-multipart python-dotenv pandas numpy openpyxl xlrd supabase tenacity langchain-core langchain-google-genai langchain-groq langchain-openai pytest
```

### 4. Install frontend dependencies

```powershell
cd frontend
npm install
cd ..
```

## Run locally

Start the backend from the repository root:

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Start the frontend in a second terminal:

```powershell
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The backend API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs), and the health check is available at [http://localhost:8000/health](http://localhost:8000/health).

## API overview

| Method | Route                             | Purpose                                            |
| ------ | --------------------------------- | -------------------------------------------------- |
| `GET`  | `/health`                         | Check backend availability                         |
| `POST` | `/upload`                         | Upload a CSV or Excel file and start processing    |
| `GET`  | `/status/{sheet_id}`              | Read pipeline status                               |
| `GET`  | `/dashboard/{sheet_id}`           | Get preview, cleaning report, insights, and charts |
| `POST` | `/chat/{sheet_id}`                | Ask a natural-language question about a sheet      |
| `POST` | `/undo/{log_id}`                  | Revert a cleaning action                           |
| `GET`  | `/api/files/{bucket}/{file_path}` | Serve a locally available stored file              |

Additional Business OS routes are mounted from `app/api/`.

## Test and quality checks

Run the Python test suite from the repository root:

```powershell
python -m pytest -q
```

Run frontend linting and a production build:

```powershell
cd frontend
npm run lint
npm run build
```

## Project structure

```text
app/                  FastAPI application and processing agents
app/agents/           Detection, cleaning, analysis, chart, insight, and Q&A agents
app/api/              Business and integration routers
frontend/             Next.js application
supabase/migrations/  Database and storage schema
tests/                Backend tests
local_storage/        Local raw and cleaned sheet storage
sample_*.xlsx         Example workbooks for development and tests
```

## Processing flow

1. The frontend uploads a workbook to `POST /upload`.
2. The backend stores the raw file and creates a sheet record.
3. A background pipeline detects the sheet type, cleans the data, analyzes it, selects charts, and generates insights.
4. The frontend polls `GET /status/{sheet_id}` and loads the completed result from `GET /dashboard/{sheet_id}`.
5. Follow-up questions are handled by `POST /chat/{sheet_id}` inside the configured Q&A execution limits.

## Security notes

- Keep `.env`, `frontend/.env.local`, Supabase service-role keys, and LLM API keys out of version control.
- Review Supabase Row Level Security policies in the migrations before deploying multi-tenant workloads.
- Change the default `BACKEND_INTERNAL_SECRET` and webhook credentials for any non-local environment.
- Restrict CORS origins before exposing the backend publicly; local development currently allows all origins.
