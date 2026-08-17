import json
import time
import re
from typing import Dict, Any, List, Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, RetryError

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from app.config import settings
from app.database import log_model_call

# Model Chains per task as specified in Section 6 of context.md / Master Prompt
MODEL_CHAIN: Dict[str, List[Dict[str, str]]] = {
    "detect_type": [
        {"provider": "groq", "model": "llama-3.3-70b-versatile"},
        {"provider": "google", "model": "gemini-2.0-flash-lite"}
    ],
    "clean": [
        {"provider": "google", "model": "gemini-2.0-flash-lite"},
        {"provider": "groq", "model": "llama-3.1-8b-instant"}
    ],
    "analyze": [
        {"provider": "google", "model": "gemini-2.0-flash"},
        {"provider": "groq", "model": "llama-3.3-70b-versatile"}
    ],
    "chart_select": [
        {"provider": "groq", "model": "llama-3.3-70b-versatile"},
        {"provider": "google", "model": "gemini-2.0-flash-lite"}
    ],
    "insight_gen": [
        {"provider": "google", "model": "gemini-2.0-flash"},
        {"provider": "mistral", "model": "mistral-small-latest"}
    ],
    "qa_agent": [
        {"provider": "openrouter", "model": "qwen/qwen-2.5-coder-32b-instruct"},
        {"provider": "openrouter", "model": "deepseek/deepseek-chat"}
    ]
}

class MaxAttemptsExceeded(Exception):
    """Raised when total attempt cap (5) across all models in chain is exhausted."""
    pass

class RateLimitError(Exception):
    """Raised when provider returns HTTP 429 rate limit."""
    pass

class BadResponseError(Exception):
    """Raised when provider returns invalid or unparseable response."""
    pass

def _get_langchain_llm(provider: str, model_name: str):
    """Instantiate provider-agnostic LangChain LLM wrapper."""
    if provider == "google":
        key = settings.GOOGLE_API_KEY
        if not key:
            raise ValueError("GOOGLE_API_KEY is not set")
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=key,
            temperature=0.1
        )
    elif provider == "groq":
        key = settings.GROQ_API_KEY
        if not key:
            raise ValueError("GROQ_API_KEY is not set")
        return ChatGroq(
            model=model_name,
            groq_api_key=key,
            temperature=0.1
        )
    elif provider == "openrouter":
        key = settings.OPENROUTER_API_KEY
        if not key:
            raise ValueError("OPENROUTER_API_KEY is not set")
        return ChatOpenAI(
            model=model_name,
            openai_api_key=key,
            openai_api_base="https://openrouter.ai/api/v1",
            temperature=0.1
        )
    elif provider == "mistral":
        # Mistral can be invoked via Mistral API or OpenRouter
        key = settings.MISTRAL_API_KEY or settings.OPENROUTER_API_KEY
        if not key:
            raise ValueError("MISTRAL_API_KEY / OPENROUTER_API_KEY is not set")
        if settings.MISTRAL_API_KEY:
            return ChatOpenAI(
                model=model_name,
                openai_api_key=settings.MISTRAL_API_KEY,
                openai_api_base="https://api.mistral.ai/v1",
                temperature=0.1
            )
        else:
            return ChatOpenAI(
                model=f"mistralai/{model_name}",
                openai_api_key=settings.OPENROUTER_API_KEY,
                openai_api_base="https://openrouter.ai/api/v1",
                temperature=0.1
            )
    else:
        raise ValueError(f"Unknown provider: {provider}")

def extract_json_from_text(text: str) -> Dict[str, Any]:
    """Helper to extract valid JSON from model responses containing markdown or raw JSON."""
    text = text.strip()
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Extract ```json ... ``` blocks
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Find first { and last }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end+1])
        except json.JSONDecodeError:
            pass

    raise BadResponseError(f"Could not parse valid JSON from LLM output: {text[:200]}")

def call_single_attempt(provider: str, model_name: str, system_prompt: str, user_prompt: str) -> str:
    """Invoke LLM once and handle provider errors."""
    try:
        llm = _get_langchain_llm(provider, model_name)
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=user_prompt))
        
        response = llm.invoke(messages)
        content = response.content
        if isinstance(content, list):
            # Convert list response elements to text if returned as structured blocks
            content = "".join([str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content])
        return str(content)
    except Exception as e:
        err_str = str(e).lower()
        if "429" in err_str or "rate limit" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
            raise RateLimitError(f"Rate limit 429 on {provider}/{model_name}: {e}")
        elif "timeout" in err_str or "timed out" in err_str or "deadline" in err_str:
            raise TimeoutError(f"Timeout on {provider}/{model_name}: {e}")
        else:
            raise BadResponseError(f"API Error on {provider}/{model_name}: {e}")

def call_model_with_retry(
    task: str,
    system_prompt: str,
    user_prompt: str,
    sheet_id: Optional[str] = None,
    expect_json: bool = True
) -> Any:
    """
    Executes model invocation following the retry/fallback policy:
    - Max 2 local retries per model before switching to next model in chain.
    - Global hard cap: 5 attempts total per task across all models.
    - RateLimitError -> instant switch to next model (no local retry).
    - TimeoutError / BadResponseError -> exponential backoff (1s, 2s) then retry same model.
    - Logs every attempt to model_call_logs table.
    """
    chain = MODEL_CHAIN.get(task, [
        {"provider": "google", "model": "gemini-2.0-flash"},
        {"provider": "groq", "model": "llama-3.3-70b-versatile"}
    ])

    global_attempt = 0
    max_attempts = settings.MODEL_MAX_ATTEMPTS  # 5
    max_local_retries = settings.MODEL_RETRY_PER_MODEL  # 2

    last_exception = None

    for model_info in chain:
        provider = model_info["provider"]
        model_name = model_info["model"]
        full_model_identifier = f"{provider}/{model_name}"

        for local_try in range(max_local_retries):
            global_attempt += 1
            if global_attempt > max_attempts:
                err_msg = f"Task '{task}' failed after max {max_attempts} global attempts across models."
                log_model_call(sheet_id, task, full_model_identifier, global_attempt, "failed", err_msg)
                raise MaxAttemptsExceeded(err_msg)

            try:
                # Exponential backoff on local retry 2
                if local_try > 0:
                    backoff_seconds = 2 ** (local_try - 1)  # 1s, 2s
                    time.sleep(backoff_seconds)

                raw_output = call_single_attempt(provider, model_name, system_prompt, user_prompt)
                
                if expect_json:
                    parsed_output = extract_json_from_text(raw_output)
                    log_model_call(sheet_id, task, full_model_identifier, global_attempt, "success")
                    return parsed_output
                else:
                    log_model_call(sheet_id, task, full_model_identifier, global_attempt, "success")
                    return raw_output.strip()

            except RateLimitError as rle:
                last_exception = rle
                log_model_call(sheet_id, task, full_model_identifier, global_attempt, "rate_limited", str(rle))
                # Rate limit -> break local loop immediately to switch model
                break

            except TimeoutError as te:
                last_exception = te
                log_model_call(sheet_id, task, full_model_identifier, global_attempt, "timeout", str(te))
                continue  # Retry same model locally up to max_local_retries

            except BadResponseError as bre:
                last_exception = bre
                log_model_call(sheet_id, task, full_model_identifier, global_attempt, "failed", str(bre))
                continue  # Retry same model locally up to max_local_retries

            except Exception as ex:
                last_exception = ex
                log_model_call(sheet_id, task, full_model_identifier, global_attempt, "failed", str(ex))
                continue

    err_msg = f"All models in chain exhausted for task '{task}'. Last error: {last_exception}"
    raise MaxAttemptsExceeded(err_msg)
