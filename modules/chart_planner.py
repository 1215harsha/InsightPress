import os
import json
import re
import time
import random
import logging
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from modules.gemini_config import gemini_model

load_dotenv()


# ── Fallback: rule-based chart planner (no AI needed) ─────────────────────────
def _rule_based_plan(profile_json):
    """
    Build a chart plan purely from the data profile without any AI call.
    Covers: line (time series), bar (top categories), histogram, scatter, box.
    """
    try:
        if isinstance(profile_json, str):
            profile = json.loads(profile_json)
        else:
            profile = profile_json

        # Extract column types from ydata-profiling description
        variables = profile.get("variables", {})
    except Exception:
        variables = {}

    # Also accept a plain dict summary
    if not variables and isinstance(profile_json, dict):
        variables = {col: {"type": str(dtype)} for col, dtype in profile_json.get("types", {}).items()}

    date_cols = []
    numeric_cols = []
    cat_cols = []

    for col, meta in variables.items():
        col_type = str(meta.get("type", "")).upper()
        if col_type in ("DATE", "DATETIME", "TIMESERIES") or "DATE" in col.upper() or col.lower() in ("date", "ds", "timestamp", "time", "month", "year"):
            date_cols.append(col)
        elif col_type in ("NUMERIC", "REAL", "INT", "FLOAT", "INTEGER") or pd.api.types.is_numeric_dtype(meta.get("type")):
            numeric_cols.append(col)
        elif col_type in ("CATEGORICAL", "BOOLEAN", "TEXT", "OBJECT"):
            cat_cols.append(col)

    plan = []

    # Line chart: date vs best numeric
    if date_cols and numeric_cols:
        plan.append({
            "type": "line",
            "columns": [date_cols[0], numeric_cols[0]],
            "rationale": f"Time series trend of {numeric_cols[0]} over {date_cols[0]}"
        })
        # Second line if multiple numerics
        if len(numeric_cols) > 1:
            plan.append({
                "type": "line",
                "columns": [date_cols[0], numeric_cols[1]],
                "rationale": f"Time series trend of {numeric_cols[1]} over {date_cols[0]}"
            })

    # Bar chart: top categories
    if cat_cols:
        plan.append({
            "type": "bar",
            "columns": [cat_cols[0]],
            "rationale": f"Distribution of records by {cat_cols[0]}"
        })
        if len(cat_cols) > 1:
            plan.append({
                "type": "bar",
                "columns": [cat_cols[1]],
                "rationale": f"Distribution of records by {cat_cols[1]}"
            })

    # Histogram: first numeric
    if numeric_cols:
        plan.append({
            "type": "histogram",
            "columns": [numeric_cols[0]],
            "rationale": f"Distribution of {numeric_cols[0]}"
        })

    # Scatter: first two numerics
    if len(numeric_cols) >= 2:
        plan.append({
            "type": "scatter",
            "columns": [numeric_cols[0], numeric_cols[1]],
            "rationale": f"Correlation between {numeric_cols[0]} and {numeric_cols[1]}"
        })

    return plan[:6]  # cap at 6


# ── Retry wrapper ──────────────────────────────────────────────────────────────
def _call_with_retry(fn, max_retries=3, base_delay=5):
    """Call fn() with exponential backoff on 429 errors."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                if attempt < max_retries - 1:
                    wait = base_delay * (2 ** attempt) + random.uniform(0, 2)
                    time.sleep(wait)
                    continue
            raise  # re-raise non-429 or final attempt errors
    raise RuntimeError("Max retries exceeded due to API quota limits.")


# ── Main function ──────────────────────────────────────────────────────────────
def plan_charts(profile_json, profile_summary, *, use_ai=True):
    api_key = os.getenv("GOOGLE_API_KEY") if use_ai else None

    # Try AI first; fall back to rule-based on quota errors
    if api_key:
        try:
            from google import genai

            def _ai_call():
                client = genai.Client(api_key=api_key)
                prompt = f"""
Given this data profile (JSON), list up to 6 chart types (with columns) that best explain the data to a non-technical manager.
Output as a JSON array of objects: [{{"type": "...", "columns": [...], "rationale": "..."}}].
Do not include any explanations or extra text, just the JSON array.
Data Profile: {profile_json}
"""
                response = client.models.generate_content(
                    model=gemini_model(),
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )
                text = response.text.strip()
                if text.startswith("```json"):
                    text = text[7:]
                elif text.startswith("```"):
                    text = text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()
                match = re.search(r'(\[.*\])', text, re.DOTALL)
                json_str = match.group(1) if match else text
                plan = json.loads(json_str)
                if not isinstance(plan, list) or not all(
                    isinstance(chart, dict)
                    and isinstance(chart.get('type'), str)
                    and isinstance(chart.get('columns'), list)
                    and all(isinstance(column, str) for column in chart['columns'])
                    and isinstance(chart.get('rationale'), str)
                    for chart in plan
                ):
                    raise ValueError('Invalid Gemini chart plan')
                return plan[:6]

            return _call_with_retry(_ai_call)

        except Exception as error:
            logging.getLogger(__name__).warning('Gemini chart plan unavailable (%s). Using local rules.', type(error).__name__)

    # No API key at all — use rule-based
    return _rule_based_plan(profile_summary)
