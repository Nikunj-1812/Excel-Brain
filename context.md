# Sheet Brain — Technical Context Document

## 1. Product Overview

**Sheet Brain** is a domain-agnostic, AI-powered spreadsheet analyzer. A user uploads any `.xlsx`/`.csv` file — sales data, student records, patient visits, inventory, HR attendance, anything tabular — and the system autonomously cleans it, visualizes it, generates insights, and answers natural-language questions about it.

**Positioning:** the "no-DAX, no-learning-curve" alternative to Power BI for SMBs, freelancers, teachers, and small teams who have data in spreadsheets but no BI team.

**Core promise:** Upload → Clean → Visualize → Understand → Ask, in one flow, with full transparency (cleaning report + undo) and multi-model resilience (no single point of failure on free-tier AI providers).

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                     │
│  Upload UI → Dashboard → Chat panel → Cleaning report → Export│
└───────────────────────────┬───────────────────────────────────┘
                             │ REST / Server Actions
┌───────────────────────────▼───────────────────────────────────┐
│                    Backend (Next.js API + Python microservice) │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              LangGraph Agent Orchestrator                 │ │
│  │  detect_type → clean → analyze → chart → insight → (Q&A)  │ │
│  └─────────────────────────────────────────────────────────┘ │
│  Model Router (Gemini / Groq / OpenRouter, retry ≤5)           │
└───────────────────────────┬───────────────────────────────────┘
                             │
┌───────────────────────────▼───────────────────────────────────┐
│  Supabase: Postgres (metadata, logs) + Storage (raw/cleaned)   │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Agentic AI Layer — LangGraph Design

### 3.1 Why LangGraph
Sheet Brain's pipeline isn't strictly linear — cleaning decisions can loop (re-check after imputation), Q&A needs persistent conversational state, and error/retry handling needs conditional branching. LangGraph's stateful graph model (nodes + edges + shared state) fits this better than a flat prompt chain.

### 3.2 State Schema

```python
from typing import TypedDict, Optional, List, Dict, Any
from langgraph.graph import StateGraph, END

class SheetState(TypedDict):
    raw_df_ref: str            # storage pointer to uploaded file
    sheet_type: Optional[str]  # "sales" | "student" | "medical" | "hr" | "generic"
    cleaning_log: List[Dict]   # every change made, for undo
    cleaned_df_ref: Optional[str]
    analysis: Optional[Dict]   # trends, outliers, correlations
    charts: Optional[List[Dict]]  # chart configs (type, x, y, title)
    insights: Optional[str]
    chat_history: List[Dict]   # for Q&A follow-ups
    attempt_count: int         # global retry counter, capped at 5
    error: Optional[str]
```

### 3.3 Graph Nodes

| Node | Responsibility | Model tier |
|---|---|---|
| `detect_type` | Inspect column names/patterns → classify sheet domain | Groq Llama 70B (fast) |
| `clean` | Null detection, mean/median/mode imputation, dedupe, type-fix | Gemini Flash-Lite |
| `clean_report` | Diff raw vs cleaned, produce human-readable summary + undo payload | rule-based (no LLM) |
| `analyze` | Trends, outliers, correlations, top/bottom performers | Gemini 2.5 Flash |
| `chart_select` | Pick chart type per insight (line/bar/histogram/scatter) | Groq Llama 70B |
| `insight_gen` | Plain-language summary + recommendations, domain-aware prompt | Gemini 2.5 Flash |
| `qa_agent` | NL question → pandas code → execute → NL answer | OpenRouter Qwen3 Coder |
| `error_handler` | Central retry/fallback logic, surfaces clear error at cap | rule-based |

### 3.4 Edges (conditional routing)

```python
graph = StateGraph(SheetState)

graph.add_node("detect_type", detect_type_node)
graph.add_node("clean", clean_node)
graph.add_node("clean_report", clean_report_node)
graph.add_node("analyze", analyze_node)
graph.add_node("chart_select", chart_select_node)
graph.add_node("insight_gen", insight_gen_node)
graph.add_node("qa_agent", qa_agent_node)
graph.add_node("error_handler", error_handler_node)

graph.set_entry_point("detect_type")

graph.add_conditional_edges(
    "detect_type",
    lambda s: "error_handler" if s.get("error") else "clean",
)
graph.add_edge("clean", "clean_report")
graph.add_edge("clean_report", "analyze")
graph.add_conditional_edges(
    "analyze",
    lambda s: "error_handler" if s.get("error") else "chart_select",
)
graph.add_edge("chart_select", "insight_gen")
graph.add_edge("insight_gen", END)  # dashboard ready; qa_agent entered separately on chat message

graph.add_conditional_edges(
    "error_handler",
    lambda s: END if s["attempt_count"] >= 5 else "clean",  # re-enter at failure point
)

app = graph.compile()
```

`qa_agent` is invoked as a **separate sub-graph entry point** per chat message, sharing the same `SheetState` (specifically `cleaned_df_ref` and `chat_history`), so follow-up questions retain context — this is the agentic memory piece.

### 3.5 Retry / Fallback Policy (enforced inside every node)

```python
MODEL_CHAIN = {
    "clean": ["gemini-2.5-flash-lite", "groq-llama-3.1-8b"],
    "analyze": ["gemini-2.5-flash", "groq-llama-3.3-70b"],
    "insight_gen": ["gemini-2.5-flash", "mistral-small"],
    "qa_agent": ["openrouter-qwen3-coder", "openrouter-deepseek-v3"],
}

def call_model_with_retry(task: str, prompt: str, state: SheetState) -> str:
    chain = MODEL_CHAIN[task]
    attempts = 0
    for model in chain:
        for local_try in range(2):  # max 2 tries per model
            attempts += 1
            state["attempt_count"] = attempts
            if attempts > 5:
                state["error"] = f"{task} failed after 5 attempts across all models"
                raise MaxAttemptsExceeded(state["error"])
            try:
                return invoke(model, prompt)
            except RateLimitError:
                break  # instant switch to next model, no local retry
            except (TimeoutError, BadResponseError):
                backoff(local_try)  # 1s, 2s exponential
                continue
    raise MaxAttemptsExceeded("all models in chain exhausted")
```

---

## 4. Backend

### 4.1 Services
- **Next.js API routes / Server Actions** — auth, file upload handling, triggering the agent pipeline, serving dashboard data
- **Python microservice (FastAPI)** — hosts the LangGraph app + pandas execution sandbox (isolated, since `qa_agent` generates and runs pandas code — must be sandboxed, no arbitrary file/network access)
- **Job queue** — for larger sheets, cleaning/analysis runs async; use Supabase Realtime or a lightweight queue (BullMQ if Node-side, or Celery if Python-side) so the UI can show live progress per node

### 4.2 Database Schema (Supabase / Postgres)

```sql
create table sheets (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id),
  filename text not null,
  sheet_type text,
  raw_storage_path text not null,
  cleaned_storage_path text,
  status text default 'uploaded', -- uploaded | cleaning | analyzing | ready | error
  created_at timestamptz default now()
);

create table cleaning_logs (
  id uuid primary key default gen_random_uuid(),
  sheet_id uuid references sheets(id),
  column_name text,
  action text,        -- 'filled_mean' | 'filled_mode' | 'dropped_row' | 'type_fixed'
  before_value text,
  after_value text,
  created_at timestamptz default now()
);

create table insights (
  id uuid primary key default gen_random_uuid(),
  sheet_id uuid references sheets(id),
  summary text,
  chart_configs jsonb,
  created_at timestamptz default now()
);

create table chat_messages (
  id uuid primary key default gen_random_uuid(),
  sheet_id uuid references sheets(id),
  role text, -- 'user' | 'assistant'
  content text,
  created_at timestamptz default now()
);

create table model_call_logs (
  id uuid primary key default gen_random_uuid(),
  sheet_id uuid references sheets(id),
  task text,
  model_used text,
  attempt_number int,
  status text, -- 'success' | 'rate_limited' | 'timeout' | 'failed'
  created_at timestamptz default now()
);
```

### 4.3 Sandboxed Q&A Execution
`qa_agent` translates natural language into pandas code, but that code **must never run unrestricted**:
- Execute inside a restricted `exec()` context with only `pandas`, `numpy` in scope
- No `os`, `sys`, `subprocess`, `open()` access
- Timeout per execution (e.g. 5s)
- Row/column output size cap before returning to the LLM for the final natural-language answer

---

## 5. Frontend — Advanced UI

### 5.1 Stack
- **Next.js (App Router)** + **Tailwind** + **shadcn/ui** for consistent, accessible components
- **Recharts** for chart rendering (auto-selected chart type from `chart_select` node)
- **React state** for live pipeline progress (no localStorage — session-scoped)

### 5.2 Key Screens

| Screen | Purpose |
|---|---|
| **Upload** | Drag-drop, file validation, immediate preview of raw columns |
| **Pipeline progress** | Live status per LangGraph node (detect → clean → analyze → chart → insight), so the user sees *what the agent is doing*, not a blank spinner |
| **Cleaning report** | Before/after diff table, per-column change summary, "Undo this change" per row |
| **Dashboard** | Auto-generated charts + insight summary cards, domain-aware framing (e.g. "weak students" for a student sheet vs "top performers" for a sales sheet) |
| **Chat panel** | Persistent Q&A, shows the generated pandas logic collapsed (for trust/transparency), answer in plain language |
| **Export** | One-click PDF (charts + insights + summary) |

### 5.3 Design Principles

- **Transparency over magic** — every automated decision (cleaning, chart choice) is inspectable and reversible; this is the core trust differentiator vs a black-box tool
- **No jargon** — insights and UI copy avoid BI terminology (no "DAX", no "measures") since the target user is explicitly *not* a data analyst
- **Progressive disclosure** — dashboard shows summary first, raw data and logs are one click deeper

### 5.4 Advanced Motion & Visual Polish

Plain shadcn/Tailwind gives a functional UI but feels static for an "agent working live" experience. Adding motion libraries specifically where they earn their place — pipeline progress, chart entrance, chat streaming — not decoratively everywhere.

**Libraries:**
```json
{
  "framer-motion": "^11.3.0",
  "magic-ui": "not an npm package — component source copied via CLI, same model as shadcn/ui",
  "@number-flow/react": "^0.5.0",
  "canvas-confetti": "^1.9.0"
}
```

- **Framer Motion** — the actual animation engine underneath most of this. Used for:
  - Pipeline progress node transitions (`detect_type → clean → analyze → chart → insight`) animate in sequence with `AnimatePresence`, so the user visually tracks the agent moving through the graph instead of a generic spinner
  - Cleaning-report row reveal (`staggerChildren`) when the diff table populates
  - Chat message enter/exit animations in the Q&A panel

- **Magic UI** — installed like shadcn (`npx shadcn@latest add "https://magicui.design/r/<component>.json"`), built on top of Framer Motion + Tailwind. Specific components worth pulling in:
  - `AnimatedBeam` — literally draws a connecting line between two elements; perfect for visualizing the orchestrator → agent-node relationship on a "how it works" or live-status view
  - `BorderBeam` — animated border highlight on the card currently being processed by the agent (e.g. the "Cleaning" step card glows while that node is active)
  - `ShimmerButton` / `NumberTicker` — for the upload CTA and for animating stat numbers on the dashboard (e.g. "42 nulls fixed" counting up rather than snapping in)
  - `Marquee` — optional, for scrolling through detected insights/highlights if there are many

- **@number-flow/react** — smooth digit-rolling transitions for dashboard KPI numbers (row count, nulls fixed, top performer value) when the analysis completes; more precise easing than Magic UI's `NumberTicker` for financial-looking figures.

- **canvas-confetti** — one-shot celebratory burst when analysis completes successfully (sparingly — once per completed run, not on every micro-step, so it stays meaningful rather than noisy).

**Where motion is deliberately avoided:** the cleaning-report diff table and the Q&A generated-code panel stay static/instant — these are trust surfaces where the user is reading precise information, and animation there would slow comprehension rather than help it.

---

## 6. Multi-Model Routing Summary

| Task | Primary | Fallback | Why |
|---|---|---|---|
| Sheet-type detection | Groq Llama 3.3 70B | Gemini Flash-Lite | fast classification |
| Cleaning decisions | Gemini 2.5 Flash-Lite | Groq Llama 3.1 8B | simple, high volume |
| Analysis | Gemini 2.5 Flash | Groq Llama 3.3 70B | reasoning quality |
| Chart selection | Groq Llama 3.3 70B | Gemini Flash-Lite | fast, low-stakes |
| Insight generation | Gemini 2.5 Flash | Mistral Small | language quality |
| Q&A / code-gen | OpenRouter Qwen3 Coder | OpenRouter DeepSeek V3 | coding strength |

Global cap: **5 attempts max per task**, 2 local retries per model before switching, rate-limit errors switch immediately (no local retry on 429).

---

## 7. Domain-Agnostic Design

`detect_type` node uses column-name + value-pattern heuristics (not a hardcoded business-only list):

```python
DOMAIN_SIGNATURES = {
    "student": ["roll_no", "attendance", "marks", "grade", "subject"],
    "medical": ["patient_id", "diagnosis", "visit_date", "doctor"],
    "sales": ["revenue", "product", "region", "order_id"],
    "hr": ["employee_id", "department", "leave", "salary"],
    "inventory": ["sku", "stock", "reorder_level"],
}
```

`insight_gen` and `chart_select` receive the detected domain in their prompt context, which changes the *framing* of output (e.g. "students falling behind" vs "underperforming regions") without changing the underlying pipeline.

---

## 8. Libraries & Dependencies (exact)

### 8.1 Frontend (`package.json`)
```json
{
  "dependencies": {
    "next": "^15.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "@supabase/supabase-js": "^2.45.0",
    "@supabase/ssr": "^0.5.0",
    "tailwindcss": "^3.4.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.5.0",
    "lucide-react": "^0.400.0",
    "recharts": "^2.12.0",
    "xlsx": "^0.18.5",
    "react-dropzone": "^14.2.0",
    "@tanstack/react-table": "^8.20.0",
    "jspdf": "^2.5.0",
    "jspdf-autotable": "^3.8.0",
    "zod": "^3.23.0",
    "react-hook-form": "^7.52.0",
    "sonner": "^1.5.0"
  },
  "devDependencies": {
    "typescript": "^5.5.0",
    "@types/node": "^20.14.0",
    "@types/react": "^19.0.0",
    "eslint": "^9.0.0",
    "eslint-config-next": "^15.0.0"
  }
}
```
- **shadcn/ui** — not an npm dependency; components are copied into `components/ui/` via `npx shadcn@latest add button card table dialog badge progress`. Built on Radix primitives, styled with Tailwind.
- **react-dropzone** — upload UI with drag-drop + file-type validation.
- **@tanstack/react-table** — cleaned-data preview table with sorting/filtering.
- **jspdf + jspdf-autotable** — client-side PDF export as an alternative to server-side rendering (simpler, no headless browser needed for v1).

### 8.2 Backend — Python microservice (`requirements.txt`)
```
fastapi==0.115.0
uvicorn[standard]==0.30.0
langgraph==0.2.0
langchain-core==0.3.0
langchain-google-genai==2.0.0
langchain-groq==0.2.0
langchain-openai==0.2.0        # used for OpenRouter (OpenAI-compatible endpoint)
pandas==2.2.2
numpy==1.26.4
openpyxl==3.1.5                # xlsx read/write engine for pandas
python-multipart==0.0.9        # file upload handling in FastAPI
pydantic==2.8.0
supabase==2.7.0                # Python client for storage + DB writes
tenacity==9.0.0                # retry/backoff decorator, used inside call_model_with_retry
python-dotenv==1.0.1
RestrictedPython==7.4          # sandboxing for qa_agent's generated pandas code
reportlab==4.2.0                # alternative server-side PDF generation for richer reports
```
- **langgraph** — the agent graph engine (Section 3).
- **langchain-google-genai / langchain-groq / langchain-openai** — thin model-provider wrappers so `call_model_with_retry` can swap providers with the same `.invoke()` interface.
- **openpyxl** — required by pandas to actually read/write `.xlsx` (pandas alone doesn't parse Excel).
- **tenacity** — cleaner declarative retry/backoff than hand-rolled loops; wraps each model call.
- **RestrictedPython** — compiles the LLM-generated pandas snippet with a restricted builtins set before `exec()`, so `qa_agent` output can't reach `os`/`subprocess`/filesystem.

### 8.3 Backend — Next.js API routes (Node side, no separate install beyond §8.1)
Server Actions call the FastAPI microservice over HTTP for anything agent/pandas-related; Next.js itself only needs `@supabase/supabase-js` for auth/storage/DB reads that don't require the Python sandbox.

### 8.4 Database
- **Supabase Postgres** — schema in Section 4.2, managed via Supabase CLI migrations (`supabase migration new`, `supabase db push`).
- **Supabase Storage** — two buckets: `raw-sheets` (private) and `cleaned-sheets` (private), signed URLs for frontend downloads.

### 8.5 Dev/Ops
- **Docker** — FastAPI service containerized separately from Next.js for independent scaling (the pandas sandbox is CPU-bound, Next.js is I/O-bound).
- **Vercel** — Next.js frontend hosting.
- **Railway or Fly.io** — FastAPI microservice hosting (both have generous free/hobby tiers).

---

## 9. Roadmap (this module)

1. Core infra: upload, storage, LangGraph skeleton (detect → clean → analyze)
2. Cleaning agent + cleaning report/undo UI
3. Chart + insight agents, dashboard UI
4. Q&A agent with sandboxed pandas execution
5. PDF export
6. Domain signature expansion (education, healthcare, HR, etc.)

*(Later, standalone system may be folded back into the broader multi-agent business platform: [[social-ai-agent]] — social, support, sales modules — as originally scoped.)*
