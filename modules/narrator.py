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
    rows = profile_summary.get("num_rows", "N/A")
    cols = profile_summary.get("num_cols", "N/A")
    columns = ", ".join(profile_summary.get("columns", [])[:8])
    charts = len(chart_plan) if chart_plan else 0
    forecast_note = ""
    if forecast_result:
        mape = format_error_rate(forecast_result.get("mape"))
        method = forecast_result.get("method", "ML")
        forecast_note = f" A {method} forecast was generated with in-sample MAPE of {mape}."

    return (
        f"This dataset contains {rows} records across {cols} columns including: {columns}. "
        f"{charts} visualizations were generated to highlight key trends, distributions, and correlations in the data."
        f"{forecast_note} "
        f"Review the charts below for detailed insights. Consider investigating columns with high missing rates or outliers for data quality improvements."
    )


def generate_narrative(profile_summary, chart_plan, forecast_result):
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        try:
            from google import genai

            def _ai_call():
                client = genai.Client(api_key=api_key)
                prompt = f"""
You are a data analyst. Write a concise executive-level narrative based on these:
- Data summary: {profile_summary}
- Recommended charts: {chart_plan}
- Forecast result: {forecast_result}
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
