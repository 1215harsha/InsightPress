import os
import google.generativeai as genai
from dotenv import load_dotenv
import pandas as pd

load_dotenv()


def narrate_chart(chart, df):
    try:
        cols = [c for c in chart.get("columns", []) if c in df.columns]
        sample = df[cols].head(10).to_dict(orient='records') if cols else []
    except Exception:
        sample = []

    try:
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        prompt = f"""
You are a data analyst. Explain the following chart for a business reader:
- Chart Type: {chart.get('type')}
- Columns: {', '.join(cols) if cols else 'N/A'}
- Chart Title: {chart.get('title')}
- Chart Rationale: {chart.get('rationale')}
- Data Sample: {sample}
In 2-3 sentences, describe what this chart shows, mention any visible trends, clusters, or outliers, and provide an actionable insight if possible.
"""
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return "Narrative temporarily unavailable (API limit or configuration). The chart shows the described variables and their relationships visually."
