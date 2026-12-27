import os
import time
import random
import logging
from dotenv import load_dotenv
from modules.forecast_metrics import format_error_rate
from modules.gemini_config import gemini_model

load_dotenv()


def _call_with_retry(fn, max_retries=3, base_delay=5):
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                if attempt < max_retries - 1:
                    time.sleep(base_delay * (2 ** attempt) + random.uniform(0, 2))
                    continue
            raise
    raise RuntimeError("Max retries exceeded.")


def _fallback_narrative(profile_summary, chart_plan, forecast_result):
    rows = profile_summary.get("num_rows", 0)
    cols = profile_summary.get("num_cols", 0)
    missing = profile_summary.get("missing", {})
    total_missing = sum(missing.values())
    quality = f"{total_missing:,} cells are missing."
    if total_missing:
        column = max(missing, key=missing.get)
        quality += f" {column} has the most missing values ({missing[column]:,})."
    forecast_note = ""
    if forecast_result:
        mape = format_error_rate(forecast_result.get("mape"))
        method = forecast_result.get("method", "ML")
        target = forecast_result.get("target_column", "the selected metric")
        forecast_note = f" The {method} forecast covers {target}. Its in-sample MAPE is {mape}."

    return (
        f"The dataset contains {rows:,} rows and {cols:,} columns. {quality} "
        f"The report includes {len(chart_plan or [])} charts."
        f"{forecast_note}"
    )


def generate_narrative(profile_summary, chart_plan, forecast_result, *, use_ai=True):
    api_key = os.getenv("GOOGLE_API_KEY") if use_ai else None
    if api_key:
        try:
            from google import genai

            def _ai_call():
                client = genai.Client(api_key=api_key)
                prompt = f"""
You are a data analyst. Write a concise executive-level narrative based on these:
- Data summary: {profile_summary}
- Recommended charts: {chart_plan}
- Forecast result: {forecast_result.get('explanation') if forecast_result else 'No forecast'}
Focus on key findings, outliers, correlations, data quality issues, and the forecast. Use clear, non-technical language.
"""
                response = client.models.generate_content(
                    model=gemini_model(),
                    contents=prompt
                )
                return response.text.strip()

            narrative = _call_with_retry(_ai_call)
            if narrative:
                return narrative

        except Exception as e:
            logging.getLogger(__name__).warning("Gemini summary unavailable (%s). Using a statistical summary.", type(e).__name__)

    return _fallback_narrative(profile_summary, chart_plan, forecast_result)
