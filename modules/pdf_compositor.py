from fpdf import FPDF
import os
import tempfile
import json
import textwrap


class InsightPressPDF(FPDF):
    def header(self):
        self.set_fill_color(30, 30, 60)
        self.rect(0, 0, 210, 18, 'F')
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(255, 255, 255)
        self.cell(0, 18, 'InsightPress | Automated Data Analysis Report', align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

    def section_title(self, title):
        self.set_font('Helvetica', 'B', 13)
        self.set_fill_color(45, 62, 80)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, title, ln=True, fill=True)
        self.set_text_color(30, 30, 30)
        self.ln(2)

    def body_text(self, text, font_size=10):
        self.set_font('Helvetica', '', font_size)
        self.set_text_color(50, 50, 50)
        # wrap long text
        for line in text.split('\n'):
            wrapped = textwrap.wrap(line, width=110) or ['']
            for wl in wrapped:
                self.cell(0, 6, wl, ln=True)
        self.ln(2)

    def kv_row(self, key, value):
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(30, 30, 60)
        self.cell(60, 6, str(key) + ':', border='B')
        self.set_font('Helvetica', '', 9)
        self.set_text_color(50, 50, 50)
        self.cell(0, 6, str(value)[:100], border='B', ln=True)


def compose_pdf(cover_title, data_profile, chart_infos, chart_narrations, forecast, narrative,
                quality_notes=None, recommendations=None):
    pdf = InsightPressPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # ---- Cover / Title ----
    pdf.set_font('Helvetica', 'B', 22)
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
                pdf.set_font('Helvetica', 'B', 9)
                pdf.cell(0, 6, f'  {k}:', ln=True)
                for sk, sv in list(v.items())[:20]:
                    pdf.kv_row(f'    {sk}', sv)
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
        pdf.section_title('Charts & Visual Explanations')
        for chart, narration in zip(chart_infos, chart_narrations or []):
            pdf.set_font('Helvetica', 'B', 11)
            pdf.set_text_color(30, 30, 60)
            title = chart.get('title', 'Chart')[:90]
            pdf.cell(0, 8, title, ln=True)
            img_path = chart.get('img_path')
            if img_path and os.path.exists(img_path):
                try:
                    pdf.image(img_path, x=15, w=175)
                except Exception:
                    pass
            pdf.set_font('Helvetica', 'I', 9)
            pdf.set_text_color(80, 80, 80)
            if narration:
                for line in textwrap.wrap(narration, width=110):
                    pdf.cell(0, 5, line, ln=True)
            pdf.ln(6)

    # ---- Forecast ----
    if forecast:
        pdf.section_title('ML Forecasting')
        plot_path = forecast.get('plot') or forecast.get('forecast_plot')
        if plot_path and os.path.exists(plot_path):
            try:
                pdf.image(plot_path, x=15, w=175)
            except Exception:
                pass
        explanation = forecast.get('explanation', '')
        if explanation:
            pdf.body_text(explanation)
        mape = forecast.get('mape')
        if mape is not None:
            pdf.kv_row('MAPE', str(round(float(mape), 4)) if str(mape) != 'nan' else 'N/A')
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
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as f:
        tmp_path = f.name
    pdf.output(tmp_path)
    with open(tmp_path, 'rb') as f:
        pdf_bytes = f.read()
    os.unlink(tmp_path)
    return pdf_bytes
