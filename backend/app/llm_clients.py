"""
LLM client + fallback chain for NL -> SQL generation.

Order tried, in this exact sequence:

  1. PRIMARY_MODEL   (default: gpt-5.5)         -> openai chat completion
  2. FALLBACK_MODEL  (default: gpt-4.1)         -> openai chat completion
  3. script_fallback (deterministic Python)     -> rule-based templates

Each LLM call returns a strict JSON object: {sql, chart, explain}.
On parse/connection/timeout failure we move to the next provider.
The script fallback ALWAYS returns a valid (possibly empty) JSON object.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Callable, Optional

from app.config import llm_config
from prompts.sql_prompt import (
    build_messages_for_user_question,
    extract_project_number,
    table_names,
    columns_for,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class SQLGenerationResult:
    sql: str
    chart: Optional[dict[str, Any]]
    explain: str
    model_used: str            # 'gpt-5.5', 'gpt-4.1', 'script-fallback'
    raw_response: str = ""     # for debugging
    error: Optional[str] = None


@dataclass
class SummaryResult:
    text: str
    model_used: str
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

_PROJECT_DETAIL_HINTS = (
    "about", "more", "detail", "details", "info", "information",
    "tell me", "describe", "what is", "who is", "show me", "lookup",
    "profile", "overview", "summary of",
)


def _try_project_detail_sql(user_text: str) -> Optional[dict[str, Any]]:
    """Deterministic SQL for 'tell me about project RSNDN-#####' — no LLM wait."""
    pn = extract_project_number(user_text)
    if not pn:
        return None
    lower = (user_text or "").lower()
    if not any(h in lower for h in _PROJECT_DETAIL_HINTS):
        return None

    # Escape single quotes in project number (shouldn't happen with RSNDN-#####)
    safe_pn = pn.replace("'", "''")
    sql = f"""
SELECT
  p.project_number,
  p.project_name,
  p.project_type,
  p.status,
  p.address,
  p.city,
  p.state,
  p.planned_start,
  p.planned_end,
  p.actual_start,
  p.actual_end,
  p.estimated_value,
  p.gross_sq_ft,
  p.floors,
  c.client_name,
  r.region_name,
  r.region_code,
  pm.first_name || ' ' || pm.last_name AS project_manager,
  sup.first_name || ' ' || sup.last_name AS superintendent
FROM projects p
JOIN clients c ON p.client_id = c.client_id
JOIN regions r ON p.region_id = r.region_id
LEFT JOIN employees pm ON p.project_manager_id = pm.employee_id
LEFT JOIN employees sup ON p.superintendent_id = sup.employee_id
WHERE p.project_number = '{safe_pn}'
""".strip()

    return {
        "sql": sql,
        "chart": None,
        "explain": f"Full project profile for {pn} with client, region, and leadership.",
    }


def generate_sql(user_text: str, conversation_summary: str = "") -> SQLGenerationResult:
    """Run the primary -> fallback -> script chain and return whichever
    one produces a valid JSON payload first.
    """
    fast = _try_project_detail_sql(user_text)
    if fast:
        logger.info("generate_sql: project-detail fast path for %s", extract_project_number(user_text))
        return SQLGenerationResult(
            sql=fast.get("sql", "") or "",
            chart=fast.get("chart"),
            explain=fast.get("explain", "") or "",
            model_used="project-detail-template",
        )

    messages = build_messages_for_user_question(user_text, conversation_summary)

    api_key = (llm_config.OPENAI_API_KEY or "").strip()
    primary = (llm_config.PRIMARY_MODEL or "").strip()
    fallback = (llm_config.FALLBACK_MODEL or "").strip()

    last_error: Optional[str] = None

    if api_key:
        for model in [m for m in (primary, fallback) if m]:
            try:
                result = _call_openai_chat(model, messages)
                if result is not None:
                    return SQLGenerationResult(
                        sql=result.get("sql", "") or "",
                        chart=result.get("chart"),
                        explain=result.get("explain", "") or "",
                        model_used=model,
                        raw_response=result.get("_raw", ""),
                    )
            except Exception as ex:  # noqa: BLE001
                logger.warning("Model %s failed: %s", model, ex)
                last_error = f"{model}: {ex}"

    logger.warning("All LLM providers failed (%s); using script fallback", last_error)
    script = _script_fallback(user_text)
    return SQLGenerationResult(
        sql=script.get("sql", "") or "",
        chart=script.get("chart"),
        explain=script.get("explain", "") or "",
        model_used="script-fallback",
        error=last_error,
    )


# ---------------------------------------------------------------------------
# Summary generator — translates SQL + result rows into a 1-3 sentence
# natural language answer. Uses the same primary -> fallback chain.
# ---------------------------------------------------------------------------

SUMMARY_SYSTEM_PROMPT = """You are a data analyst writing a single-paragraph answer for a business user. You are given the user's question, the SQL that ran, and a small preview of the returned rows.

Your job: produce ONE short paragraph (1-3 sentences, max ~60 words) that directly answers the question using the data. Mention concrete numbers, leading values, or notable groupings visible in the preview. Do NOT include the SQL. Do NOT repeat the table column-by-column. Do NOT say things like "the query returned" or "results are shown above". Do NOT use markdown, code fences, or bullet lists. Plain text only.

If the preview is empty, say so honestly in one sentence and suggest a broader filter.
Match the language of the user's question (English or Arabic)."""


def generate_summary(
    user_text: str,
    executed_sql: str,
    rows_preview: str,
    row_count: int,
    chart_generated: bool = False,
    language_hint: str = "auto",
) -> SummaryResult:
    """Produce a short business-friendly summary of the query result.

    Falls back across the same model chain as `generate_sql`. The script
    fallback returns a minimal but accurate statement.
    """
    user_block = (
        f"USER QUESTION:\n{user_text.strip()}\n\n"
        f"EXECUTED SQL:\n{executed_sql.strip()}\n\n"
        f"ROW COUNT: {row_count}\n\n"
        f"PREVIEW (first rows):\n{rows_preview.strip() or '(no rows)'}\n\n"
        f"CHART GENERATED: {'yes' if chart_generated else 'no'}\n"
        f"LANGUAGE: {language_hint}"
    )
    messages = [
        {"role": "system", "content": SUMMARY_SYSTEM_PROMPT.strip()},
        {"role": "user", "content": user_block},
    ]

    api_key = (llm_config.OPENAI_API_KEY or "").strip()
    primary = (llm_config.PRIMARY_MODEL or "").strip()
    fallback = (llm_config.FALLBACK_MODEL or "").strip()
    last_error: Optional[str] = None

    if api_key:
        for model in [m for m in (primary, fallback) if m]:
            try:
                text = _call_openai_text(model, messages)
                if text:
                    return SummaryResult(text=text, model_used=model)
            except Exception as ex:  # noqa: BLE001
                logger.warning("Summary via %s failed: %s", model, ex)
                last_error = f"{model}: {ex}"

    return SummaryResult(
        text=_script_summary(row_count, rows_preview),
        model_used="script-fallback",
        error=last_error,
    )


def _is_reasoning_model(model: str) -> bool:
    return model.lower().startswith(("gpt-5", "o1", "o3", "o4"))


def _call_openai_text(
    model: str,
    messages: list[dict[str, str]],
    *,
    max_tokens: int = 600,
) -> Optional[str]:
    """Plain text chat completion — no JSON enforcement.

    Reasoning models (gpt-5.x, o1, o3, o4) reject custom ``temperature``; only
    the API default is allowed, so we omit it for those models.
    """
    from openai import OpenAI

    client = OpenAI(api_key=llm_config.OPENAI_API_KEY, timeout=llm_config.REQUEST_TIMEOUT)
    kwargs: dict[str, Any] = {"model": model, "messages": messages}
    if _is_reasoning_model(model):
        kwargs["max_completion_tokens"] = max(max_tokens, 800)
    else:
        kwargs["max_tokens"] = max_tokens
        kwargs["temperature"] = llm_config.TEMPERATURE_NL

    resp = client.chat.completions.create(**kwargs)
    if not resp or not resp.choices:
        return None
    return (resp.choices[0].message.content or "").strip()


def generate_rag_answer(
    user_text: str,
    rag_context: str,
    system_prompt: str,
    conversation_history: Optional[list] = None,
    language_note: str = "",
) -> SummaryResult:
    """Answer a question from document excerpts (primary -> fallback chain)."""
    user_block = f"""DOCUMENT EXCERPTS:
{rag_context.strip()}

USER QUESTION:
{user_text.strip()}
{language_note}""".strip()

    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt.strip()},
    ]
    for turn in conversation_history or []:
        role = (turn.get("role") or "").lower()
        content = (turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_block})

    api_key = (llm_config.OPENAI_API_KEY or "").strip()
    primary = (llm_config.PRIMARY_MODEL or "").strip()
    fallback = (llm_config.FALLBACK_MODEL or "").strip()
    last_error: Optional[str] = None

    if api_key:
        for model in [m for m in (primary, fallback) if m]:
            try:
                text = _call_openai_text(model, messages, max_tokens=1200)
                if text:
                    return SummaryResult(text=text, model_used=model)
            except Exception as ex:  # noqa: BLE001
                logger.warning("RAG answer via %s failed: %s", model, ex)
                last_error = f"{model}: {ex}"

    return SummaryResult(
        text="I could not generate an answer from the retrieved document excerpts.",
        model_used="none",
        error=last_error,
    )


def _script_summary(row_count: int, rows_preview: str) -> str:
    """Last-resort deterministic summary when both models fail."""
    if row_count == 0 or not rows_preview.strip():
        return (
            "No matching rows were returned. Try broadening the filters or "
            "ask the question with a wider date range."
        )
    return f"Returned {row_count} row(s). See the table below for details."


# ---------------------------------------------------------------------------
# OpenAI call (uses the openai SDK directly — no LangChain dependency for
# the SQL pipeline; result-explanation node can still use LangChain).
# ---------------------------------------------------------------------------

def _call_openai_chat(model: str, messages: list[dict[str, str]]) -> Optional[dict[str, Any]]:
    """Make a chat-completion call. Returns parsed JSON or None on failure."""
    from openai import OpenAI

    client = OpenAI(
        api_key=llm_config.OPENAI_API_KEY,
        timeout=llm_config.REQUEST_TIMEOUT,
    )
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
    }
    # Reasoning models use `max_completion_tokens` and reject `max_tokens` +
    # custom temperature. Headroom is needed because reasoning tokens are
    # counted against this budget.
    if _is_reasoning_model(model):
        kwargs["max_completion_tokens"] = max(llm_config.MAX_TOKENS_SQL, 4000)
    else:
        kwargs["max_tokens"] = llm_config.MAX_TOKENS_SQL
        kwargs["temperature"] = llm_config.TEMPERATURE_SQL

    resp = client.chat.completions.create(**kwargs)
    if not resp or not resp.choices:
        return None
    raw = resp.choices[0].message.content or ""
    parsed = _parse_json_response(raw)
    if parsed is None:
        logger.warning("Model %s returned non-JSON: %r", model, raw[:200])
        return None
    parsed["_raw"] = raw
    return parsed


def _parse_json_response(raw: str) -> Optional[dict[str, Any]]:
    """Best-effort JSON parsing — strips code fences if present."""
    text = (raw or "").strip()
    if text.startswith("```"):
        # Remove opening fence (```json or ```)
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Salvage: find the first {...} block.
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None


# ---------------------------------------------------------------------------
# Script fallback — deterministic, narrow, no hallucination
# ---------------------------------------------------------------------------

_COUNT_TRIGGERS = ("how many", "count of", "count the", "count", "number of", "total number of")
_LIST_TRIGGERS = ("list all", "list every", "show all", "show every", "list", "show", "display all", "display")

_STOPWORDS = {
    "a", "an", "the", "all", "every", "some", "any", "of", "for", "in",
    "on", "by", "with", "to", "from", "and", "or", "please", "me", "us",
}


def _script_fallback(user_text: str) -> dict[str, Any]:
    """Last-resort generator: only handles unambiguous, schema-grounded
    patterns. Everything else returns an empty SQL with an honest message.
    """
    tables = set(table_names())
    text = (user_text or "").lower().strip().rstrip("?.! ")
    if not text or not tables:
        return _empty("The language model is unavailable and the question is too complex for the safety fallback. Please try again.")

    # Count pattern: pick the first table-like word AFTER the trigger phrase.
    for trigger in _COUNT_TRIGGERS:
        if trigger in text:
            tail = text.split(trigger, 1)[1]
            table = _first_table_word(tail, tables)
            if table:
                return {
                    "sql": f"SELECT COUNT(*) AS count FROM {table}",
                    "chart": None,
                    "explain": f"Total number of rows in {table}.",
                }

    # List/show pattern.
    for trigger in _LIST_TRIGGERS:
        if text.startswith(trigger) or (" " + trigger + " ") in (" " + text + " "):
            tail = text.split(trigger, 1)[1]
            table = _first_table_word(tail, tables)
            if table:
                return {
                    "sql": f"SELECT * FROM {table} LIMIT 100",
                    "chart": None,
                    "explain": f"First 100 rows of {table}.",
                }

    return _empty(
        "The language model is unavailable. Please rephrase the question or "
        "try again in a moment."
    )


def _first_table_word(tail: str, tables: set[str]) -> str:
    """Scan a phrase left-to-right; return the first word that resolves
    to a known table. Stopwords are skipped."""
    for raw in re.findall(r"[a-z_]+", tail.lower()):
        if raw in _STOPWORDS:
            continue
        resolved = _resolve_table(raw, tables)
        if resolved:
            return resolved
    return ""


def _resolve_table(word: str, tables: set[str]) -> str:
    """Map a singular/plural user word to an actual table name.
    Exact > pluralised > singularised > substring (longest prefix wins)."""
    w = word.lower().strip().strip("_")
    if not w:
        return ""
    if w in tables:
        return w
    if (w + "s") in tables:
        return w + "s"
    if w.endswith("s") and w[:-1] in tables:
        return w[:-1]
    if w.endswith("ies") and (w[:-3] + "y") in tables:
        return w[:-3] + "y"
    # Prefix match: prefer the table whose name *starts with* the word.
    prefix_hits = sorted(
        [t for t in tables if t.startswith(w)],
        key=lambda t: (len(t), t),
    )
    if prefix_hits:
        return prefix_hits[0]
    return ""


def _empty(msg: str) -> dict[str, Any]:
    return {"sql": "", "chart": None, "explain": msg}
