import os
import time
import random
import pandas as pd
from dotenv import load_dotenv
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


def _fallback_narration(chart, df):
    """Generate a basic statistical narration without AI."""
    chart_type = chart.get("type", "chart")
    cols = [c for c in chart.get("columns", []) if c in df.columns]
    title = chart.get("title", "")

    if not cols:
        return f"This {chart_type} chart shows the relationship between the selected variables."

    descriptions = []
    for col in cols[:2]:
        if pd.api.types.is_numeric_dtype(df[col]):
            mn = round(df[col].mean(), 2)
            mx = round(df[col].max(), 2)
            mi = round(df[col].min(), 2)
            descriptions.append(f"**{col}** ranges from {mi} to {mx} with an average of {mn}")
        else:
            counts = df[col].value_counts()
            top = counts.index[0] if not counts.empty else "N/A"
            n_unique = df[col].nunique()
            descriptions.append(f"**{col}** has {n_unique} unique values; most common is '{top}'")

    summary = ". ".join(descriptions)
    return f"{title}: {summary}. Review this chart to identify patterns, outliers, or opportunities for optimization."


def narrate_chart(chart, df, *, use_ai=True):
    api_key = os.getenv("GOOGLE_API_KEY") if use_ai else None
    try:
        cols = [c for c in chart.get("columns", []) if c in df.columns]
        sample = df[cols].head(10).to_dict(orient='records') if cols else []
    except Exception:
        sample = []

    if api_key:
        try:
            from google import genai

            def _ai_call():
                client = genai.Client(api_key=api_key)
                prompt = f"""
You are a data analyst. Explain the following chart for a business reader:
- Chart Type: {chart.get('type')}
- Columns: {', '.join(cols) if cols else 'N/A'}
- Chart Title: {chart.get('title')}
- Chart Rationale: {chart.get('rationale')}
- Data Sample: {sample}
In 2-3 sentences, describe what this chart shows, mention any visible trends, clusters, or outliers, and provide an actionable insight if possible.
"""
                response = client.models.generate_content(
                    model=gemini_model(),
                    contents=prompt
                )
                return response.text.strip()

            narration = _call_with_retry(_ai_call)
            if narration:
                return narration

        except Exception:
            return _fallback_narration(chart, df)

    return _fallback_narration(chart, df)
