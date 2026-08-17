# Sheet Brain — Agents Specification

Companion to `context.md`. Where `context.md` covers system architecture, this document defines each agent individually: its role, exact I/O contract, system prompt template, tools/libraries it touches, and failure behavior.

---

## Agent Index

| # | Agent | Node name | Model (primary → fallback) |
|---|---|---|---|
| 1 | Type Detector | `detect_type` | Groq Llama 3.3 70B → Gemini Flash-Lite |
| 2 | Cleaning Agent | `clean` | Gemini 2.5 Flash-Lite → Groq Llama 3.1 8B |
| 3 | Clean Report Builder | `clean_report` | rule-based, no LLM |
| 4 | Analysis Agent | `analyze` | Gemini 2.5 Flash → Groq Llama 3.3 70B |
| 5 | Chart Selector | `chart_select` | Groq Llama 3.3 70B → Gemini Flash-Lite |
| 6 | Insight Generator | `insight_gen` | Gemini 2.5 Flash → Mistral Small |
| 7 | Q&A Agent | `qa_agent` | OpenRouter Qwen3 Coder → OpenRouter DeepSeek V3 |
| 8 | Error Handler / Router | `error_handler` | rule-based, no LLM |

---

## 1. Type Detector

**Role:** Look at column names, sample values, and dtypes; classify which domain the sheet belongs to.

**Input:**
```python
{
  "columns": List[str],
  "sample_rows": List[Dict],  # first 20 rows
  "dtypes": Dict[str, str]
}
```

**Output:**
```python
{
  "sheet_type": Literal["sales", "student", "medical", "hr", "inventory", "generic"],
  "confidence": float,
  "matched_signals": List[str]
}
```

**System prompt template:**
```
You are a data classification agent. Given column names and sample rows,
classify the sheet into exactly one domain from: sales, student, medical,
hr, inventory, generic. Use column-name and value patterns as evidence.
Respond ONLY with JSON matching this schema: {schema}

Columns: {columns}
Sample rows: {sample_rows}
```

**Tools/libraries:** none beyond the LLM call itself — pure classification, no code execution. Falls back to keyword-matching against `DOMAIN_SIGNATURES` (see `context.md` §7) if the model call fails entirely (last-resort, non-LLM fallback so the pipeline never fully blocks here).

**Guardrail:** if `confidence < 0.5`, `sheet_type` is forced to `"generic"` rather than guessing — downstream prompts fall back to neutral framing.

---

## 2. Cleaning Agent

**Role:** Decide, per column, how to handle nulls and malformed values, then execute the transformation with pandas (the LLM decides the *strategy*, pandas does the *execution* — the LLM never touches raw data directly).

**Input:**
```python
{
  "column_stats": Dict[str, Dict],  # {col: {null_pct, dtype, sample_values, is_numeric}}
  "sheet_type": str
}
```

**Output:**
```python
{
  "strategy": Dict[str, str]  # {col: "fill_mean" | "fill_median" | "fill_mode" | "drop_rows" | "fill_unknown"}
}
```

**System prompt template:**
```
You are a data-cleaning strategist. For each column below, choose ONE
strategy: fill_mean, fill_median, fill_mode, drop_rows, or fill_unknown.

Rules:
- Numeric column, low outlier skew → fill_mean
- Numeric column, high outlier skew → fill_median
- Categorical column → fill_mode (or fill_unknown if no clear mode)
- If null_pct > 60%, prefer drop_rows for that column's affected rows
- Never invent values beyond these five strategies

Column stats: {column_stats}
Respond ONLY with JSON: {schema}
```

**Execution (pandas, post-decision):**
```python
import pandas as pd

def apply_cleaning(df: pd.DataFrame, strategy: dict, log: list) -> pd.DataFrame:
    for col, action in strategy.items():
        before_nulls = df[col].isna().sum()
        if action == "fill_mean":
            val = df[col].mean()
            df[col] = df[col].fillna(val)
        elif action == "fill_median":
            val = df[col].median()
            df[col] = df[col].fillna(val)
        elif action == "fill_mode":
            val = df[col].mode().iloc[0] if not df[col].mode().empty else "Unknown"
            df[col] = df[col].fillna(val)
        elif action == "drop_rows":
            df = df.dropna(subset=[col])
        elif action == "fill_unknown":
            df[col] = df[col].fillna("Unknown")
        log.append({"column": col, "action": action, "affected_rows": int(before_nulls)})
    df = df.drop_duplicates()
    return df
```

**Tools/libraries:** `pandas`, `numpy` (mean/median/mode computation).

**Guardrail:** `apply_cleaning` never runs LLM-generated code — only LLM-generated *strategy labels* mapped to a fixed, hand-written function. This is deliberate: arbitrary code execution is reserved only for the sandboxed Q&A agent (§7), not the cleaning step.

---

## 3. Clean Report Builder

**Role:** Turn `cleaning_log` into a human-readable diff for the UI, plus an undo payload.

**Input:** `cleaning_log: List[Dict]` (from §2)

**Output:**
```python
{
  "summary": str,  # "3 columns cleaned, 42 rows affected, 0 rows dropped"
  "per_column": List[Dict],  # human-readable per-column change description
  "undo_payload": Dict  # enough info to restore raw_df_ref
}
```

**No LLM call** — pure Python string formatting over `cleaning_log`. Kept deterministic on purpose: the cleaning report is a trust surface, so it must never hallucinate.

---

## 4. Analysis Agent

**Role:** Find trends, outliers, and correlations in the cleaned data, framed by `sheet_type`.

**Input:**
```python
{
  "cleaned_df_summary": Dict,  # describe(), value_counts() for key columns, correlation matrix
  "sheet_type": str
}
```

**Output:**
```python
{
  "trends": List[str],
  "outliers": List[Dict],
  "correlations": List[Dict],  # {col_a, col_b, coefficient, interpretation}
  "top_performers": List[Dict],
  "bottom_performers": List[Dict]
}
```

**System prompt template:**
```
You are a data analyst specializing in {sheet_type} data. Given the
statistical summary below, identify:
1. Notable trends
2. Outliers (with the column and value)
3. Meaningful correlations (ignore weak ones under |0.3|)
4. Top and bottom performers if the data supports ranking

Be specific with numbers. Do not invent data not present in the summary.

Statistical summary: {cleaned_df_summary}
Respond ONLY with JSON: {schema}
```

**Tools/libraries:** `pandas.DataFrame.describe()`, `pandas.DataFrame.corr()`, `scipy.stats` (optional, for outlier z-score computation) — these run in Python *before* the prompt is built, so the LLM reasons over a compact statistical summary rather than raw rows (keeps token usage low and avoids the model inventing numbers from a huge raw dump).

---

## 5. Chart Selector

**Role:** Map each analysis finding to an appropriate chart type and axis configuration.

**Input:** `analysis` output from §4, plus column dtypes.

**Output:**
```python
{
  "charts": List[{
    "type": Literal["line", "bar", "histogram", "scatter", "pie"],
    "x": str, "y": str,
    "title": str
  }]
}
```

**Decision rules (encoded in prompt, not free-form):**
- Time-series column present + numeric metric → `line`
- Categorical column + numeric aggregate → `bar`
- Single numeric distribution → `histogram`
- Two numeric columns with correlation found → `scatter`
- Categorical proportions (≤6 categories) → `pie`

**Tools/libraries:** none for decision-making; the frontend renders the chosen config via **Recharts** (`LineChart`, `BarChart`, `Histogram` via `BarChart` bucketed, `ScatterChart`, `PieChart`).

---

## 6. Insight Generator

**Role:** Turn structured analysis + chart list into a plain-language, domain-framed narrative summary with recommendations.

**Input:** `analysis` (§4) + `sheet_type`.

**Output:** `insights: str` (markdown-formatted, 150-300 words)

**System prompt template:**
```
You are writing a business/data summary for a non-technical {sheet_type}
audience. No jargon (no "DAX", "regression coefficient", etc — plain
language only). Use the framing appropriate to {sheet_type}:
- student data → talk about students, subjects, attendance
- sales data → talk about products, regions, revenue
- medical data → talk about patients, visit patterns
- generic → neutral business language

Summarize the trends, outliers, and top/bottom findings below into a
short narrative with 2-3 concrete recommendations.

Analysis: {analysis}
```

**Tools/libraries:** none beyond the LLM call — pure generation over already-computed structured data (never re-derives numbers itself, to avoid hallucinated statistics).

---

## 7. Q&A Agent

**Role:** Convert a natural-language question into pandas code, execute it in a sandbox, and return a natural-language answer. This is the only agent with code-execution privileges.

**Input:**
```python
{
  "question": str,
  "cleaned_df_ref": str,
  "column_schema": Dict[str, str],
  "chat_history": List[Dict]  # prior Q&A turns for follow-up context
}
```

**Output:**
```python
{
  "generated_code": str,   # shown collapsed in UI for transparency
  "result": Any,           # scalar, list, or small table
  "answer": str            # natural-language explanation of result
}
```

**System prompt template (code generation step):**
```
You write pandas code to answer questions about a DataFrame called `df`.
Schema: {column_schema}
Conversation so far: {chat_history}

Question: {question}

Rules:
- Only use pandas/numpy operations on `df`
- Do not import anything
- Do not use file, network, or system calls
- Assign the final result to a variable named `result`
- Output ONLY the code, no explanation
```

**Sandboxed execution:**
```python
import RestrictedPython
from RestrictedPython import compile_restricted, safe_globals

def run_qa_code(code: str, df):
    byte_code = compile_restricted(code, filename="<qa_agent>", mode="exec")
    restricted_globals = safe_globals.copy()
    restricted_globals.update({"df": df, "pd": pd, "np": np, "result": None})
    exec(byte_code, restricted_globals)
    return restricted_globals.get("result")
```
Enforce a 5-second execution timeout (e.g. via `signal.alarm` on Unix or a subprocess with `timeout`) and cap `result` size (max 200 rows / 50 cols) before it's passed back to the LLM for the natural-language answer step.

**Tools/libraries:** `RestrictedPython`, `pandas`, `numpy`.

**Second LLM call (answer generation):**
```
Given this question: {question}
And this computed result: {result}
Write a short, plain-language answer (1-3 sentences).
```

---

## 8. Error Handler / Router

**Role:** Central place every node's `call_model_with_retry` failure routes to. Not itself a reasoning agent — pure control flow (see `context.md` §3.5 for the retry policy it enforces).

**Behavior:**
- If `attempt_count < 5`: re-enter the graph at the failed node with the next model in the chain
- If `attempt_count >= 5`: set a user-facing error message, end the graph run, log the failure to `model_call_logs` for later review

**No LLM call.**

---

## Cross-Agent Guardrails (apply to all)

- Every LLM call requests **JSON-only output** with an explicit schema in the prompt — no free-text parsing of structured fields.
- No agent except **Q&A** ever executes LLM-generated code; all other agents' LLM output is a label/decision consumed by hand-written Python.
- No agent invents numbers — every numeric claim in `insight_gen` or `analyze` traces back to a value computed by pandas beforehand, not generated by the model.
- All prompts are domain-aware via `sheet_type`, but never hardcode business-only assumptions — `generic` is always a valid, fully-supported fallback path.
