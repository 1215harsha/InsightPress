from fpdf import FPDF
from matplotlib import get_data_path
import os
import json
from pathlib import Path
from modules.forecast_metrics import format_error_rate


class InsightPressPDF(FPDF):
    def header(self):
        self.set_fill_color(30, 30, 60)
        self.rect(0, 0, 210, 18, 'F')
        self.set_xy(self.l_margin, 0)
        self.set_font('DejaVu', 'B', 12)
        self.set_text_color(255, 255, 255)
        self.cell(0, 18, 'InsightPress | Automated Data Analysis Report', align='C')
        self.set_y(23)

    def footer(self):
        self.set_y(-15)
        self.set_font('DejaVu', 'I', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

    def section_title(self, title):
        self.set_font('DejaVu', 'B', 13)
        self.set_fill_color(45, 62, 80)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, title, ln=True, fill=True)
        self.set_text_color(30, 30, 30)
        self.ln(2)

    def body_text(self, text, font_size=10):
        self.set_font('DejaVu', '', font_size)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 5, text, new_x='LMARGIN', new_y='NEXT')
        self.ln(2)

    def kv_row(self, key, value):
        self.set_font('DejaVu', 'B', 9)
        self.set_text_color(30, 30, 60)
        self.cell(60, 6, str(key) + ':', border='B')
        self.set_font('DejaVu', '', 9)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 6, str(value), border='B', new_x='LMARGIN', new_y='NEXT')


def compose_pdf(cover_title, data_profile, chart_infos, chart_narrations, forecast, narrative,
                quality_notes=None, recommendations=None):
    pdf = InsightPressPDF()
    fonts = Path(get_data_path()) / 'fonts' / 'ttf'
    pdf.add_font('DejaVu', fname=fonts / 'DejaVuSans.ttf')
    pdf.add_font('DejaVu', 'B', fonts / 'DejaVuSans-Bold.ttf')
    pdf.add_font('DejaVu', 'I', fonts / 'DejaVuSans-Oblique.ttf')
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # ---- Cover / Title ----
    pdf.set_font('DejaVu', 'B', 22)
    pdf.set_text_color(30, 30, 60)
    pdf.ln(10)
    pdf.multi_cell(0, 12, cover_title, align='C')
    pdf.ln(6)

    # ---- Executive Summary ----
    if narrative:
        pdf.section_title('Executive Summary')
        pdf.body_text(narrative)

    # ---- Dataset Profile ----
    pdf.section_title('Dataset Profile')
    if isinstance(data_profile, dict):
        for k, v in data_profile.items():
            if isinstance(v, dict):
                pdf.set_font('DejaVu', 'B', 9)
                pdf.cell(0, 6, f'  {k}:', ln=True)
                for sk, sv in list(v.items())[:20]:
                    pdf.kv_row(f'    {sk}', sv)
            elif isinstance(v, list):
                pdf.body_text(f"{k}: {', '.join(map(str, v))}", font_size=9)
            else:
                pdf.kv_row(k, v)
    else:
        # Try to show top-level info from JSON blob
        try:
            parsed = json.loads(str(data_profile)) if not isinstance(data_profile, dict) else data_profile
            for k, v in list(parsed.items())[:20]:
                pdf.kv_row(k, str(v)[:120])
        except Exception:
            pdf.body_text(str(data_profile)[:800])
    pdf.ln(4)

    # ---- Charts ----
    if chart_infos:
        narrations = chart_narrations or []
        for index, chart in enumerate(chart_infos):
            narration = narrations[index] if index < len(narrations) else None
            with pdf.unbreakable() as block:
                if index == 0:
                    block.section_title('Charts & Visual Explanations')
                block.set_font('DejaVu', 'B', 11)
                block.set_text_color(30, 30, 60)
                block.multi_cell(0, 7, chart.get('title', 'Chart'), new_x='LMARGIN', new_y='NEXT')
                img_path = chart.get('img_path')
                if img_path and os.path.exists(img_path):
                    block.image(img_path, x=15, w=175, h=115, keep_aspect_ratio=True)
            if narration:
                pdf.body_text(narration, font_size=9)
            pdf.ln(4)

    # ---- Forecast ----
    if forecast:
        with pdf.unbreakable() as block:
            block.section_title('ML Forecasting')
            plot_path = forecast.get('plot') or forecast.get('forecast_plot')
            if plot_path and os.path.exists(plot_path):
                block.image(plot_path, x=15, w=175, h=115, keep_aspect_ratio=True)
        explanation = forecast.get('explanation', '')
        if explanation:
            pdf.body_text(explanation)
        pdf.kv_row('In-sample MAPE', format_error_rate(forecast.get('mape')))
        pdf.kv_row('In-sample SMAPE', format_error_rate(forecast.get('smape')))
        pdf.ln(4)

    # ---- Quality Notes ----
    if quality_notes:
        pdf.section_title('Data Quality Notes')
        pdf.body_text(quality_notes)

    # ---- Recommendations ----
    if recommendations:
        pdf.section_title('Conclusion & Recommendations')
        pdf.body_text(recommendations)

    # ---- Output bytes ----
    return bytes(pdf.output())
