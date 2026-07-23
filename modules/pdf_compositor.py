from weasyprint import HTML
from jinja2 import Template
import tempfile
import json

def compose_pdf(cover_title, data_profile, chart_infos, chart_narrations, forecast, narrative, quality_notes=None, recommendations=None):
    # Format the data profile JSON properly
    try:
        if isinstance(data_profile, str):
            # Try to parse and format JSON
            parsed_json = json.loads(data_profile)
            formatted_profile = json.dumps(parsed_json, indent=2, ensure_ascii=False)
        else:
            # If it's already a dict, format it
            formatted_profile = json.dumps(data_profile, indent=2, ensure_ascii=False)
    except (json.JSONDecodeError, TypeError):
        # Fallback to original if not valid JSON
        formatted_profile = str(data_profile)
    template = """
    <html>
    <head>
      <style>
        body { font-family: Arial, sans-serif; margin: 32px; }
        h1, h2, h3 { color: #2d3e50; }
        .chart-section { margin-bottom: 40px; }
        img { width: 60%; border: 1px solid #ddd; margin: 16px 0; }
      </style>
    </head>
    <body>
      <h1>{{ cover_title }}</h1>
      <h2>Executive Summary</h2>
      <p>{{ narrative }}</p>
      <h2>Dataset Profile</h2>
      <div class="json-profile">
        <pre style="background-color: #f8f9fa; padding: 16px; border-radius: 4px; overflow-x: auto; white-space: pre-wrap; word-wrap: break-word; font-size: 11px; line-height: 1.3; border: 1px solid #e9ecef; max-height: 400px; overflow-y: auto;">{{ formatted_profile }}</pre>
      </div>
      <h2>Charts and Visual Explanations</h2>
      {% for chart, explanation in charts %}
        <div class="chart-section">
          <h3>{{ chart.title }}</h3>
          <img src="file://{{ chart.img_path }}" />
          <p><b>Explanation:</b> {{ explanation }}</p>
        </div>
      {% endfor %}
      {% if forecast %}
        <h2>ML Forecasting</h2>
        <img src="file://{{ forecast.plot }}" />
        <p><b>Explanation:</b> {{ forecast.explanation }}</p>
      {% endif %}
      {% if quality_notes %}
        <h2>Data Quality Notes</h2>
        <p>{{ quality_notes }}</p>
      {% endif %}
      {% if recommendations %}
        <h2>Conclusion & Recommendations</h2>
        <p>{{ recommendations }}</p>
      {% endif %}
    </body>
    </html>
    """
    html = Template(template).render(
        cover_title=cover_title,
        data_profile=data_profile,
        formatted_profile=formatted_profile,
        charts=zip(chart_infos, chart_narrations),
        forecast=forecast,
        narrative=narrative,
        quality_notes=quality_notes,
        recommendations=recommendations
    )
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
        HTML(string=html).write_pdf(f.name)
        f.seek(0)
        pdf_bytes = f.read()
    return pdf_bytes
