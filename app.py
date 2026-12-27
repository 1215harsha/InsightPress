from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from modules.forecast_metrics import format_error_rate


PROJECT_DIR = Path(__file__).resolve().parent
METHODS = {"Prophet": "prophet", "ARIMA": "arima", "Gradient boosting": "ml"}
ANALYSIS_KEYS = ("analysis_id", "profile", "plan", "charts", "narrations", "forecast", "summary", "pdf")


def clear_analysis():
    for key in ANALYSIS_KEYS:
        st.session_state.pop(key, None)


def load_dataset(data, name):
    dataset_id = sha256(data).hexdigest()
    if st.session_state.get("dataset_id") != dataset_id:
        clear_analysis()
        for key in ("forecast_date", "forecast_target", "gemini_for_dataset"):
            st.session_state.pop(key, None)
        try:
            frame = pd.read_csv(BytesIO(data))
        except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
            st.error(f"Could not read this CSV: {error}")
            st.stop()
        if frame.empty:
            st.error("The CSV must contain at least one data row.")
            st.stop()
        st.session_state["dataset_id"] = dataset_id
        st.session_state["dataframe"] = frame
    st.session_state["dataset_name"] = name
    return st.session_state["dataframe"]


def get_charts(frame, use_gemini):
    from modules.chart_planner import plan_charts
    from modules.profiler import profile_data
    from modules.visual_builder import build_charts

    if "charts" not in st.session_state:
        with st.spinner("Preparing charts…"):
            profile, summary = profile_data(frame)
            plan = plan_charts(profile, summary, use_ai=use_gemini)
            st.session_state["profile"] = summary
            st.session_state["plan"] = plan
            st.session_state["charts"] = build_charts(frame, plan)
    return st.session_state["charts"]


def show_overview(frame):
    missing = frame.isna().sum()
    duplicates = int(frame.duplicated().sum())
    counts = st.columns(4)
    counts[0].metric("Rows", f"{len(frame):,}")
    counts[1].metric("Columns", f"{len(frame.columns):,}")
    counts[2].metric("Missing cells", f"{missing.sum():,}")
    counts[3].metric("Duplicate rows", f"{duplicates:,}")

    st.subheader("Data preview")
    selected = st.multiselect("Columns to show", frame.columns.tolist(), placeholder="All columns")
    preview = frame[selected] if selected else frame
    st.dataframe(preview.head(100), width="stretch", hide_index=True)
    st.caption(f"Showing the first {min(100, len(frame)):,} rows. Click a header to sort the preview.")

    with st.expander("Column details", expanded=bool(missing.sum())):
        details = pd.DataFrame({
            "Column": frame.columns,
            "Type": frame.dtypes.astype(str).to_numpy(),
            "Missing": missing.to_numpy(),
            "Missing share": (missing / len(frame)).map("{:.1%}".format).to_numpy(),
            "Distinct values": frame.nunique().to_numpy(),
        })
        st.dataframe(details, width="stretch", hide_index=True)


def show_charts(frame, use_gemini):
    from modules.chart_narrator import narrate_chart

    charts = get_charts(frame, use_gemini)
    st.subheader("Charts")
    if not charts:
        st.info("This dataset has no columns that can be charted automatically.")
        return

    selected = st.selectbox("Choose a chart", range(len(charts)), format_func=lambda index: charts[index]["title"])
    explanation, visual = st.columns([1, 2], gap="large")
    chart = charts[selected]
    with explanation:
        st.markdown("**Columns in this chart**")
        st.write(", ".join(chart["columns"]))
        narrations = st.session_state.setdefault("narrations", {})
        if selected not in narrations and st.button("Explain this chart", width="stretch"):
            with st.spinner("Writing the explanation…"):
                narrations[selected] = narrate_chart(chart, frame, use_ai=use_gemini)
            st.session_state.pop("pdf", None)
        if selected in narrations:
            st.write(narrations[selected])
    visual.image(chart["img_path"], width="stretch")


def show_forecast(frame):
    from modules.forecaster import forecast_series

    st.subheader("Forecast")
    numeric = frame.select_dtypes(include="number").columns.tolist()
    date_columns = [
        col for col in frame.columns
        if col not in numeric or col.lower() in ("date", "datetime", "timestamp")
    ]
    if not numeric or not date_columns:
        st.info("Forecasting requires a date column and a numeric column.")
        return

    st.caption("Forecast a numeric column by day. If several records share a date, their values are added.")
    default_date = next((col for col in date_columns if col.lower() == "date"), date_columns[0])
    default_target = next((col for col in numeric if col.lower() == "revenue"), numeric[0])
    with st.form("forecast_settings"):
        left, right = st.columns(2)
        date_col = left.selectbox("Date column", date_columns, index=date_columns.index(default_date), key="forecast_date")
        target = right.selectbox("Value to forecast", numeric, index=numeric.index(default_target), key="forecast_target")
        method = left.selectbox("Method", METHODS)
        horizon = right.number_input("Days ahead", min_value=7, max_value=365, value=30)
        run = st.form_submit_button("Run forecast", type="primary")

    if run:
        for key in ("forecast", "summary", "pdf"):
            st.session_state.pop(key, None)
        dates = pd.to_datetime(frame[date_col], errors="coerce", utc=True)
        valid = dates[frame[target].notna()].dropna().dt.normalize()
        if valid.nunique() < 2:
            st.error("Choose columns with numeric values on at least two different dates.")
        elif (valid.max() - valid.min()).days > 36_525:
            st.error("The selected dates span more than 100 years. Check that you selected a date column.")
        else:
            with st.spinner("Calculating forecast…"):
                try:
                    result = forecast_series(frame, horizon_days=horizon, date_col=date_col, target_col=target, method=METHODS[method])
                except Exception as error:
                    st.error(f"The forecast could not run: {error}")
                else:
                    if result:
                        st.session_state["forecast"] = result
                    else:
                        st.info("There are too few usable values for this forecast.")

    result = st.session_state.get("forecast")
    if result:
        st.markdown(f"**{result['target_column']} · {result['method']}**")
        left, right = st.columns(2)
        left.metric("In-sample MAPE", format_error_rate(result["mape"]))
        right.metric("In-sample SMAPE", format_error_rate(result["smape"]))
        st.caption("These errors describe the fit to historical data. They do not measure future accuracy.")
        st.image(result["plot"], width="stretch")
        predictions = result["predictions"]
        if not predictions.empty:
            st.download_button("Download forecast CSV", predictions.to_csv(index=False), file_name="insightpress-forecast.csv", mime="text/csv")


def show_report(frame, use_gemini):
    from modules.chart_narrator import narrate_chart
    from modules.narrator import generate_narrative
    from modules.pdf_compositor import compose_pdf

    st.subheader("PDF report")
    forecast = st.session_state.get("forecast")
    st.write("The report includes the executive summary, dataset profile, and charts. Run a forecast first to include it.")
    default_title = f"{Path(st.session_state['dataset_name']).stem.replace('_', ' ')} — analysis report"
    title = st.text_input("Report title", value=default_title, max_chars=120, key=f"title_{st.session_state['dataset_id']}")
    if st.button("Generate PDF report", type="primary"):
        st.session_state.pop("pdf", None)
        with st.spinner("Building the report…"):
            try:
                charts = get_charts(frame, use_gemini)
                narrations = st.session_state.setdefault("narrations", {})
                for index, chart in enumerate(charts):
                    if index not in narrations:
                        narrations[index] = narrate_chart(chart, frame, use_ai=use_gemini)
                profile = st.session_state["profile"]
                summary = generate_narrative(profile, charts, forecast, use_ai=use_gemini)
                pdf_bytes = compose_pdf(
                    cover_title=title.strip() or default_title,
                    data_profile=profile,
                    chart_infos=charts,
                    chart_narrations=[narrations[index] for index in range(len(charts))],
                    forecast=forecast,
                    narrative=summary,
                    quality_notes=f"Missing cells: {frame.isna().sum().sum():,}. Duplicate rows: {frame.duplicated().sum():,}.",
                )
            except Exception as error:
                st.error(f"Could not generate the PDF: {error}")
            else:
                st.session_state["summary"] = summary
                st.session_state["pdf"] = (title, pdf_bytes)
    report = st.session_state.get("pdf")
    if report and report[0] == title:
        st.download_button("Download PDF", report[1], file_name="insightpress-report.pdf", mime="application/pdf", type="primary")
        st.markdown("#### Executive summary")
        st.write(st.session_state["summary"])
        bucket = os.getenv("INSIGHTPRESS_S3_BUCKET")
        if bucket and st.button("Save to S3"):
            from modules.aws_utils import upload_to_s3

            object_name = f"insightpress_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex}.pdf"
            ok, message = upload_to_s3(report[1], bucket, object_name)
            (st.success if ok else st.error)(message)


st.set_page_config(page_title="InsightPress", layout="wide", initial_sidebar_state="collapsed")
load_dotenv()
st.markdown("""
<style>
.block-container { max-width: 1140px; padding-top: 3rem; }
.insight-header { border-bottom: 1px solid #dae4dd; padding-bottom: 1.25rem; margin-bottom: 1.5rem; }
.insight-header h1 { color: #142c25; font-size: clamp(2.35rem, 5vw, 3.55rem); line-height: 1.1; letter-spacing: -.05em; margin: 0 0 .5rem; padding: 0; }
.insight-header p { color: #4b655a; font-size: 1.02rem; margin: 0; }
[data-testid="stMetric"] { background: #fff; border: 1px solid #dce6df; border-radius: .65rem; padding: .78rem 1rem; min-width: 0; }
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; }
</style>
<header class="insight-header">
    <h1>InsightPress</h1>
    <p>Explore a CSV, forecast trends, and turn your findings into a PDF.</p>
</header>
""", unsafe_allow_html=True)

with st.container(border=True):
    source_col, file_col = st.columns([1, 2], gap="large")
    source = source_col.radio("Data source", ("Upload CSV", "Sample dataset"))
    if source == "Upload CSV":
        with file_col:
            uploaded = st.file_uploader("Choose a CSV file", type=["csv"])
        if uploaded is None:
            st.stop()
        frame = load_dataset(uploaded.getvalue(), uploaded.name)
    else:
        sample = (PROJECT_DIR / "sample_data.csv").read_bytes()
        file_col.markdown("**Sample retail sales**")
        file_col.caption("1,439 rows · 23 columns · daily sales, revenue and customer metrics")
        file_col.download_button("Download sample CSV", sample, file_name="insightpress-sample.csv", mime="text/csv")
        frame = load_dataset(sample, "sample_retail_sales.csv")

    gemini_available = bool(os.getenv("GOOGLE_API_KEY"))
    if not gemini_available:
        try:
            gemini_available = bool(st.secrets.get("GOOGLE_API_KEY"))
        except (FileNotFoundError, KeyError):
            pass
    use_gemini = gemini_available and st.checkbox(
        "Use Gemini on this dataset",
        key="gemini_for_dataset",
        help="Sends a dataset profile and small samples to Google Gemini for chart suggestions and explanations.",
    )
    analysis_id = (st.session_state["dataset_id"], use_gemini)
    if st.session_state.get("analysis_id") != analysis_id:
        clear_analysis()
        st.session_state["analysis_id"] = analysis_id
    st.caption(f"Loaded {st.session_state['dataset_name']}")

section = st.segmented_control(
    "Workspace", ["Overview", "Charts", "Forecast", "Report"], default="Overview", label_visibility="collapsed",
) or "Overview"

if section == "Overview":
    show_overview(frame)
elif section == "Charts":
    show_charts(frame, use_gemini)
elif section == "Forecast":
    show_forecast(frame)
else:
    show_report(frame, use_gemini)
