"""
LangGraph Node: Chart Generation

Builds a Chart.js-compatible data payload from the SQL result DataFrame.
The frontend (react-chartjs-2) renders the chart — no server-side image
generation. The output shape is:

    {
        "type": "bar" | "line" | "pie" | "doughnut" | "scatter",
        "title": "Chart title",
        "labels": [...],
        "datasets": [
            {"label": "Series A", "data": [...]},
            ...
        ],
        "axes": {"x": "x_col_name", "y": "y_col_name"},
        "horizontal": bool,            # only for bar
        "stacked": bool,               # only for bar
    }
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)


_CHART_COLORS = [
    "#2563eb",  # blue
    "#16a34a",  # green
    "#f59e0b",  # amber
    "#dc2626",  # red
    "#7c3aed",  # violet
    "#0891b2",  # cyan
    "#db2777",  # pink
    "#65a30d",  # lime
    "#ea580c",  # orange
    "#475569",  # slate
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def user_wants_chart(user_text: str) -> bool:
    """True when the user is asking for a visualization."""
    user_lower = (user_text or "").lower()
    keywords = (
        "chart", "graph", "plot", "visualize", "visualisation", "visualization",
        "bar chart", "pie chart", "line chart", "doughnut", "donut", "scatter",
        "turn that into a bar", "turn that into a", "make a chart",
        "create a chart", "show me a chart",
    )
    return any(k in user_lower for k in keywords)


def _classify_df_columns(df: pd.DataFrame) -> Tuple[List[str], List[str]]:
    """Split DataFrame columns into categorical vs numeric."""
    categorical: List[str] = []
    numeric: List[str] = []
    for col in df.columns:
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().sum() >= max(1, len(df) // 2):
            numeric.append(col)
        else:
            categorical.append(col)
    return categorical, numeric


def _resolve_column(name, columns: List[str]) -> Optional[str]:
    """Map an LLM-supplied column name to the closest real DataFrame column.

    If ``name`` is a list/tuple, resolve only its first element (callers that
    need multi-series should use ``_resolve_columns`` instead).
    """
    if name is None:
        return None
    if isinstance(name, (list, tuple)):
        for item in name:
            resolved = _resolve_column(item, columns)
            if resolved:
                return resolved
        return None
    if not isinstance(name, str):
        name = str(name)
    if not name:
        return None
    if name in columns:
        return name
    name_lower = name.lower().replace(" ", "_")
    for col in columns:
        if col.lower() == name_lower:
            return col
    for col in columns:
        if name_lower in col.lower() or col.lower() in name_lower:
            return col
    return None


def _resolve_columns(name, columns: List[str]) -> List[str]:
    """Resolve a column name OR list of column names to actual DataFrame columns."""
    if name is None:
        return []
    if isinstance(name, (list, tuple)):
        out: List[str] = []
        for item in name:
            resolved = _resolve_column(item, columns)
            if resolved and resolved not in out:
                out.append(resolved)
        return out
    resolved = _resolve_column(name, columns)
    return [resolved] if resolved else []


def _coerce_numeric_list(series: pd.Series) -> List[Optional[float]]:
    """Convert a pandas Series to a JSON-safe list of floats (or None)."""
    values = pd.to_numeric(series, errors="coerce")
    out: List[Optional[float]] = []
    for v in values.tolist():
        if v is None or (isinstance(v, float) and pd.isna(v)):
            out.append(None)
        else:
            try:
                out.append(float(v))
            except (TypeError, ValueError):
                out.append(None)
    return out


def _stringify_labels(series: pd.Series) -> List[str]:
    return ["" if pd.isna(v) else str(v) for v in series.tolist()]


def _normalize_chart_type(raw: Optional[str], user_text: str) -> str:
    """Normalize chart type names to the small set the renderer supports."""
    t = (raw or "").strip().lower()
    if t in {"donut", "doughnut"}:
        return "doughnut"
    if t in {"pie"}:
        return "pie"
    if t in {"line"}:
        return "line"
    if t in {"scatter"}:
        return "scatter"
    if t in {"stacked_bar", "stacked-bar", "stacked"}:
        return "bar"  # we set stacked=True separately
    if t in {"stacked_area", "area"}:
        return "line"  # rendered as filled line; multi-series stack
    if t in {"multi_axis"}:
        return "line"
    if t in {"bar", "column", ""}:
        return "bar"
    return "bar"


# ---------------------------------------------------------------------------
# Chart spec validation / inference
# ---------------------------------------------------------------------------

def _chart_spec_valid_for_df(chart_spec: Dict[str, Any], df: pd.DataFrame) -> bool:
    if not chart_spec or df is None or df.empty:
        return False
    x_col = _resolve_column(chart_spec.get("x", ""), list(df.columns))
    y_cols = _resolve_columns(chart_spec.get("y", ""), list(df.columns))
    if not x_col or not y_cols:
        return False
    horizontal = bool(chart_spec.get("horizontal", False))
    value_col = x_col if horizontal else y_cols[0]
    values = pd.to_numeric(df[value_col], errors="coerce")
    return values.notna().sum() >= max(1, len(df) // 2)


def _normalize_chart_spec(
    chart_spec: Dict[str, Any],
    df: pd.DataFrame,
    user_text: str,
) -> Optional[Dict[str, Any]]:
    """Resolve x/y columns and orientation against the real DataFrame.

    Supports a list of numeric columns for ``y`` (multi-series bar/line).
    Multi-series automatically disables ``horizontal`` to keep the rendering
    sensible.
    """
    if not chart_spec or df is None or df.empty:
        return None

    spec = dict(chart_spec)
    x_col = _resolve_column(spec.get("x", ""), list(df.columns))
    y_cols = _resolve_columns(spec.get("y", ""), list(df.columns))
    if not x_col or not y_cols:
        return None

    categorical, numeric = _classify_df_columns(df)
    user_lower = (user_text or "").lower()
    horizontal_requested = bool(
        spec.get("horizontal")
        or "horizontal" in user_lower
        or "y-axis" in user_lower
        or "y axis" in user_lower
        or ("swap" in user_lower and "axis" in user_lower)
    )

    is_multi_series = len(y_cols) > 1

    if is_multi_series:
        spec["horizontal"] = False
        spec["x"] = x_col if x_col in categorical else (categorical[0] if categorical else x_col)
        spec["y"] = [c for c in y_cols if c in numeric] or y_cols
    else:
        y_col = y_cols[0]
        x_is_numeric = x_col in numeric
        y_is_numeric = y_col in numeric
        if horizontal_requested or (y_is_numeric and not x_is_numeric):
            spec["horizontal"] = True
            spec["x"] = y_col if y_is_numeric else x_col
            spec["y"] = x_col if y_is_numeric else y_col
        else:
            spec["horizontal"] = False
            spec["x"] = x_col if x_col in categorical else (categorical[0] if categorical else x_col)
            spec["y"] = y_col if y_col in numeric else (numeric[0] if numeric else y_col)

    return spec if _chart_spec_valid_for_df(spec, df) else None


def infer_chart_spec(user_text: str, df: pd.DataFrame) -> Optional[Dict[str, Any]]:
    """Build a chart spec from raw query results when the LLM omitted one."""
    if df is None or df.empty or not user_wants_chart(user_text):
        return None

    user_lower = (user_text or "").lower()
    categorical, numeric = _classify_df_columns(df)
    if not numeric:
        return None
    if not categorical:
        categorical = [c for c in df.columns if c not in numeric]
    if not categorical:
        return None

    chart_type = "bar"
    if "doughnut" in user_lower or "donut" in user_lower:
        chart_type = "doughnut"
    elif "pie" in user_lower:
        chart_type = "pie"
    elif "line" in user_lower or "trend" in user_lower:
        chart_type = "line"
    elif "scatter" in user_lower:
        chart_type = "scatter"

    horizontal = (
        "y-axis" in user_lower
        or "y axis" in user_lower
        or "horizontal" in user_lower
        or ("swap" in user_lower and "axis" in user_lower)
    )

    x_col = categorical[0]
    y_col = numeric[0]
    title = f"{y_col.replace('_', ' ').title()} by {x_col.replace('_', ' ').title()}"

    return {
        "type": chart_type,
        "x": x_col,
        "y": y_col,
        "horizontal": horizontal,
        "title": title,
    }


# ---------------------------------------------------------------------------
# Build Chart.js data
# ---------------------------------------------------------------------------

def _build_dataset(
    label: str,
    data: List[Optional[float]],
    color: str,
    *,
    chart_type: str,
    fill: bool = False,
) -> Dict[str, Any]:
    ds: Dict[str, Any] = {
        "label": label,
        "data": data,
        "backgroundColor": color,
        "borderColor": color,
        "borderWidth": 2,
    }
    if chart_type == "line":
        ds["tension"] = 0.3
        ds["fill"] = fill
        ds["pointRadius"] = 3
    elif chart_type == "scatter":
        ds["pointRadius"] = 5
    return ds


def _build_pie_dataset(data: List[Optional[float]]) -> List[Dict[str, Any]]:
    palette = [_CHART_COLORS[i % len(_CHART_COLORS)] for i in range(len(data))]
    return [{
        "data": data,
        "backgroundColor": palette,
        "borderColor": "#ffffff",
        "borderWidth": 2,
    }]


def make_chart_data_from_df(
    df: pd.DataFrame,
    chart_spec: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Build the Chart.js payload the frontend consumes."""
    if df is None or df.empty:
        logger.warning("Cannot build chart_data from empty DataFrame")
        return None

    raw_type = chart_spec.get("type", "bar")
    chart_type = _normalize_chart_type(raw_type, "")
    stacked = (raw_type or "").lower().startswith("stacked")
    title = chart_spec.get("title") or "Generated Chart"
    horizontal = bool(chart_spec.get("horizontal", False))

    x_col = _resolve_column(chart_spec.get("x", ""), list(df.columns))
    y_resolved = _resolve_columns(chart_spec.get("y", ""), list(df.columns))
    y_col = y_resolved[0] if y_resolved else None

    categorical, numeric = _classify_df_columns(df)
    if not x_col:
        x_col = categorical[0] if categorical else (df.columns[0] if len(df.columns) else None)
    if not y_col:
        y_col = numeric[0] if numeric else (
            df.columns[1] if len(df.columns) > 1 else None
        )

    if x_col is None or y_col is None:
        logger.error("chart_data: no usable x/y columns")
        return None

    # _normalize_chart_spec may have flipped x/y for horizontal bars so that
    # x is the numeric axis. Chart.js handles the visual flip via
    # indexAxis='y'; the payload itself should keep category->labels and
    # numeric->data, so undo the flip here.
    if horizontal and x_col in numeric and y_col in categorical:
        x_col, y_col = y_col, x_col
        y_resolved = [y_col] + [c for c in y_resolved if c != y_col]

    # ---- pie / doughnut ---------------------------------------------------
    if chart_type in ("pie", "doughnut"):
        labels = _stringify_labels(df[x_col])
        data = _coerce_numeric_list(df[y_col])
        return {
            "type": chart_type,
            "title": title,
            "labels": labels,
            "datasets": _build_pie_dataset(data),
            "axes": {"x": x_col, "y": y_col},
        }

    # ---- scatter ----------------------------------------------------------
    if chart_type == "scatter":
        xs = _coerce_numeric_list(df[x_col])
        ys = _coerce_numeric_list(df[y_col])
        points = [{"x": x, "y": y} for x, y in zip(xs, ys) if x is not None and y is not None]
        return {
            "type": "scatter",
            "title": title,
            "labels": [],
            "datasets": [{
                "label": f"{y_col} vs {x_col}",
                "data": points,
                "backgroundColor": _CHART_COLORS[0],
                "borderColor": _CHART_COLORS[0],
                "pointRadius": 5,
            }],
            "axes": {"x": x_col, "y": y_col},
        }

    # ---- bar / line: support multiple numeric series ----------------------
    labels = _stringify_labels(df[x_col])

    # Prefer explicit multi-series from the LLM when it returned a list.
    if len(y_resolved) > 1:
        series_cols = [c for c in y_resolved if c in df.columns][:5]
    else:
        other_numeric = [c for c in numeric if c != x_col]
        if y_col not in other_numeric and y_col in df.columns:
            other_numeric = [y_col] + [c for c in other_numeric if c != y_col]
        if not other_numeric:
            other_numeric = [y_col]
        series_cols = other_numeric[:5]  # cap to keep charts readable

    fill_line = (raw_type or "").lower() in ("stacked_area", "area")

    datasets = []
    for i, col in enumerate(series_cols):
        color = _CHART_COLORS[i % len(_CHART_COLORS)]
        data = _coerce_numeric_list(df[col])
        datasets.append(_build_dataset(
            label=col,
            data=data,
            color=color,
            chart_type=chart_type,
            fill=fill_line,
        ))

    payload: Dict[str, Any] = {
        "type": chart_type,
        "title": title,
        "labels": labels,
        "datasets": datasets,
        "axes": {"x": x_col, "y": series_cols[0] if series_cols else y_col},
    }
    if chart_type == "bar":
        payload["horizontal"] = horizontal
        payload["stacked"] = stacked
    return payload


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def chart_generation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph node: emits state['chart_data'] for the React renderer."""
    try:
        df = state.get("query_df", pd.DataFrame())
        chart_spec = state.get("chart_spec", None)
        user_text = state.get("user_text", "")

        if df is None or df.empty:
            logger.info("chart_generation: no data, skipping")
            return {
                **state,
                "chart_data": None,
                "chart_base64": None,
                "chart_generation_success": False,
                "chart_generation_error": "No data available for chart generation",
            }

        wants_chart = user_wants_chart(user_text)

        if isinstance(chart_spec, dict) and chart_spec:
            chart_spec = _normalize_chart_spec(chart_spec, df, user_text)
            if not chart_spec:
                logger.info("LLM chart spec didn't match data columns; inferring instead")

        if (not chart_spec or not _chart_spec_valid_for_df(chart_spec, df)) and wants_chart:
            chart_spec = infer_chart_spec(user_text, df)
            if chart_spec:
                logger.info(f"Inferred chart spec from user request: {chart_spec}")

        if not chart_spec:
            return {
                **state,
                "chart_data": None,
                "chart_base64": None,
                "chart_generation_success": False,
                "chart_generation_error": (
                    "No chart specification provided" if wants_chart else None
                ),
            }

        chart_data = make_chart_data_from_df(df, chart_spec)
        if chart_data is None:
            return {
                **state,
                "chart_data": None,
                "chart_base64": None,
                "chart_spec": chart_spec,
                "chart_generation_success": False,
                "chart_generation_error": "Failed to build chart data from query results",
            }

        return {
            **state,
            "chart_data": chart_data,
            "chart_base64": None,  # legacy field kept for compatibility
            "chart_spec": chart_spec,
            "chart_title": chart_data.get("title", "Generated Chart"),
            "chart_generation_success": True,
            "chart_generation_error": None,
        }

    except Exception as e:
        logger.error(f"chart_generation_node failed: {e}")
        return {
            **state,
            "chart_data": None,
            "chart_base64": None,
            "chart_generation_success": False,
            "chart_generation_error": f"Chart generation failed: {str(e)}",
        }


# ---------------------------------------------------------------------------
# Legacy shim: old code still imports make_chart_from_df. Keep a thin wrapper
# so nothing breaks at import time — but it returns None (no PNG anymore).
# ---------------------------------------------------------------------------

def make_chart_from_df(df: pd.DataFrame, chart_spec: Dict[str, Any]) -> Optional[str]:
    """Deprecated: server-side PNG generation has been removed."""
    logger.debug("make_chart_from_df is deprecated; chart_data is built instead.")
    return None
