import streamlit as st
from hashlib import sha256
from html import escape
from uuid import uuid4
from modules.profiler import profile_data
from modules.chart_planner import plan_charts
from modules.visual_builder import build_charts
from modules.forecaster import forecast_series
from modules.forecast_metrics import format_error_rate
from modules.narrator import generate_narrative
from modules.chart_narrator import narrate_chart

from modules.pdf_compositor import compose_pdf
from modules.aws_utils import upload_to_s3
from datetime import datetime
import pandas as pd
import os

# Custom CSS for modern styling
st.set_page_config(
    page_title="InsightPress", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Key Validation — supports local .env AND Streamlit Cloud secrets
from dotenv import load_dotenv
load_dotenv()

# Prefer Streamlit secrets (cloud), fall back to .env (local)
if not os.getenv("GOOGLE_API_KEY"):
    try:
        google_key = st.secrets.get("GOOGLE_API_KEY", "")
        if google_key:
            os.environ["GOOGLE_API_KEY"] = google_key
    except Exception:
        pass

if not os.getenv("GOOGLE_API_KEY"):
    st.warning(
        "⚠️ **GOOGLE_API_KEY not set** — AI features will use offline fallback mode. "
        "Add your key to `.env` (local) or Streamlit secrets (cloud) to enable full AI capabilities."
    )

# Custom CSS with enhanced styling and background
st.markdown("""
<style>
    /* Global background with subtle pattern */
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        background-image: 
            radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
            radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
        min-height: 100vh;
        padding: 2rem 0;
    }
    
    /* Statistical background elements */
    .stats-bg {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: -1;
        opacity: 0.1;
    }
    
    .stats-bg::before {
        content: "📊 📈 🔮 📋 📊 📈 🔮 📋";
        position: absolute;
        top: 10%;
        left: 5%;
        font-size: 2rem;
        animation: float 6s ease-in-out infinite;
    }
    
    .stats-bg::after {
        content: "∑ ∫ π σ μ ∞";
        position: absolute;
        top: 60%;
        right: 10%;
        font-size: 1.5rem;
        animation: float 8s ease-in-out infinite reverse;
    }
    
    @keyframes float {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-20px); }
    }
    
    /* Main container with glassmorphism */
    .main-container {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 2rem;
        margin: 0 auto;
        max-width: 1400px;
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #000000 !important;
    }
    
    /* Enhanced header with 3D effect */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 3rem 2rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        color: white;
        text-align: center;
        position: relative;
        overflow: hidden;
        box-shadow: 0 15px 35px rgba(102, 126, 234, 0.3);
    }
    
    .main-header::before {
        content: "";
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: linear-gradient(45deg, transparent, rgba(255,255,255,0.1), transparent);
        animation: shine 3s infinite;
    }
    
    @keyframes shine {
        0% { transform: translateX(-100%) translateY(-100%) rotate(45deg); }
        100% { transform: translateX(100%) translateY(100%) rotate(45deg); }
    }
    
    .main-header h1 {
        color: white !important;
        font-size: 3.5rem;
        font-weight: 800;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        position: relative;
        z-index: 1;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.95);
        font-size: 1.3rem;
        margin: 1rem 0 0 0;
        font-weight: 300;
        position: relative;
        z-index: 1;
    }
    
    /* Enhanced card styling with glassmorphism */
    .stCard {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 2rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        margin-bottom: 1.5rem;
        transition: all 0.3s ease;
        color: #000000 !important;
    }
    
    .stCard:hover {
        transform: translateY(-5px);
        box-shadow: 0 15px 40px rgba(0, 0, 0, 0.15);
    }
    
    /* Ensure all text in white containers is black */
    .stCard h1, .stCard h2, .stCard h3, .stCard h4, .stCard h5, .stCard h6,
    .stCard p, .stCard span, .stCard div {
        color: #000000 !important;
    }
    
    /* Enhanced button styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.8rem 2rem;
        font-weight: 700;
        font-size: 1.1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        position: relative;
        overflow: hidden;
    }
    
    .stButton > button::before {
        content: "";
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
        transition: left 0.5s;
    }
    
    .stButton > button:hover::before {
        left: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px) scale(1.05);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
    }
    
    /* Enhanced success message */
    .success-box {
        background: linear-gradient(135deg, #56ab2f 0%, #a8e6cf 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1.5rem 0;
        text-align: center;
        font-weight: 700;
        font-size: 1.1rem;
        box-shadow: 0 8px 25px rgba(86, 171, 47, 0.3);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.02); }
    }
    
    /* Enhanced section headers */
    .section-header {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 15px;
        margin: 2.5rem 0 1.5rem 0;
        font-weight: 700;
        font-size: 1.4rem;
        box-shadow: 0 8px 25px rgba(240, 147, 251, 0.3);
        position: relative;
        overflow: hidden;
    }
    
    .section-header::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent);
        animation: slide 2s infinite;
    }
    
    @keyframes slide {
        0% { transform: translateX(-100%); }
        100% { transform: translateX(100%); }
    }
    
    /* Enhanced forecast section */
    .forecast-section {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 20px;
        margin: 1.5rem 0;
        box-shadow: 0 15px 35px rgba(102, 126, 234, 0.3);
        position: relative;
        overflow: hidden;
    }
    
    .forecast-section::before {
        content: "🔮";
        position: absolute;
        top: -10px;
        right: -10px;
        font-size: 4rem;
        opacity: 0.1;
        animation: rotate 10s linear infinite;
    }
    
    @keyframes rotate {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    
    /* Enhanced metric cards */
    .metric-card {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
        color: #000000 !important;
    }
    
    .metric-card::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 4px;
        background: linear-gradient(90deg, #667eea, #764ba2, #f093fb);
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 15px 35px rgba(0,0,0,0.15);
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .metric-label {
        font-size: 1rem;
        color: #666;
        margin-top: 0.8rem;
        font-weight: 600;
    }
    
    /* Enhanced file uploader */
    .stFileUploader > div > div {
        border: 3px dashed #667eea;
        border-radius: 15px;
        background: rgba(102, 126, 234, 0.05);
        padding: 2rem;
        transition: all 0.3s ease;
        color: #000000 !important;
    }
    
    .stFileUploader > div > div:hover {
        border-color: #764ba2;
        background: rgba(102, 126, 234, 0.1);
        transform: scale(1.02);
    }
    
    /* Enhanced progress indicators */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
    }
    
    /* Enhanced sidebar */
    .css-1d391kg {
        background: linear-gradient(180deg, rgba(248, 249, 250, 0.9) 0%, rgba(233, 236, 239, 0.9) 100%);
        backdrop-filter: blur(10px);
        color: #000000 !important;
    }
    
    /* Chart container styling */
    .chart-container {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #000000 !important;
    }
    
    /* Floating elements */
    .floating-element {
        position: fixed;
        font-size: 2rem;
        opacity: 0.1;
        animation: float 6s ease-in-out infinite;
        pointer-events: none;
        z-index: -1;
    }
    
    .floating-element:nth-child(1) { top: 10%; left: 5%; animation-delay: 0s; }
    .floating-element:nth-child(2) { top: 20%; right: 10%; animation-delay: 1s; }
    .floating-element:nth-child(3) { top: 60%; left: 15%; animation-delay: 2s; }
    .floating-element:nth-child(4) { top: 80%; right: 5%; animation-delay: 3s; }
    
    /* Global text color rules for white containers */
    div[data-testid="stExpander"] {
        color: #000000 !important;
    }
    
    div[data-testid="stExpander"] h1, div[data-testid="stExpander"] h2, 
    div[data-testid="stExpander"] h3, div[data-testid="stExpander"] h4,
    div[data-testid="stExpander"] p, div[data-testid="stExpander"] span {
        color: #000000 !important;
    }
    
    /* Ensure all Streamlit elements in white containers have black text */
    .stMarkdown, .stText, .stJson, .stDataFrame {
        color: #000000 !important;
    }
    
    /* Override any white text in white containers */
    .main-container * {
        color: #000000 !important;
    }
    
    /* Exception for colored headers and buttons */
    .main-header *, .section-header *, .forecast-section *, 
    .stButton > button, .success-box * {
        color: inherit !important;
    }
</style>
""", unsafe_allow_html=True)

# Background elements and main container
st.markdown("""
<div class="stats-bg"></div>
<div class="floating-element">📊</div>
<div class="floating-element">📈</div>
<div class="floating-element">🔮</div>
<div class="floating-element">📋</div>
""", unsafe_allow_html=True)

# Main container wrapper
st.markdown("""
<div class="main-container">
""", unsafe_allow_html=True)

# Enhanced header with animations
st.markdown("""
<div class="main-header">
    <h1>🚀 InsightPress</h1>
    <p>Transform Your Data into Beautiful Insights with AI-Powered Analysis & Forecasting</p>
    <div style="margin-top: 1rem; font-size: 0.9rem; opacity: 0.8;">
        ✨ Advanced Analytics • 🤖 AI-Powered • 📊 Interactive Visualizations • 🔮 Predictive Forecasting
    </div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 1rem 0;">
        <h2 style="color:#667eea; margin:0;">🚀 InsightPress</h2>
        <p style="color:#888; font-size:0.85rem; margin:0.3rem 0 1rem;">AI-Powered Data Analytics</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📥 Sample Dataset")
    st.markdown(
        "New to InsightPress? Download our **sample e-commerce dataset** "
        "(1,439 rows × 23 columns, 2 years of sales data) to try all features instantly."
    )

    sample_path = os.path.join(os.path.dirname(__file__), "sample_data.csv")
    if os.path.exists(sample_path):
        with open(sample_path, "rb") as f:
            sample_bytes = f.read()
        st.download_button(
            label="⬇️ Download Sample CSV",
            data=sample_bytes,
            file_name="insightpress_sample_data.csv",
            mime="text/csv",
            help="Download a ready-to-use sample dataset with sales, revenue, forecasting data and more",
            use_container_width=True,
        )
    else:
        st.info("sample_data.csv not found in project root.")

    st.markdown("---")
    st.markdown("### 📌 How to Use")
    st.markdown("""
1. **Download** the sample CSV above *(or use your own)*
2. **Upload** it using the file uploader
3. **Review** the auto-generated data profile
4. **Generate** AI-planned charts & narrations
5. **Forecast** future trends with ML
6. **Export** a professional PDF report
7. *(Optional)* Upload to **AWS S3**
    """)

    st.markdown("---")
    st.markdown("### ⚙️ Supported Columns")
    st.markdown("""
- 📅 **Date columns** → Time series charts & forecasting
- 🔢 **Numeric columns** → Histograms, scatter, box plots
- 🏷️ **Categorical columns** → Bar charts, groupings
    """)
    st.markdown("---")
    st.markdown("### 🔑 Gemini API Key")
    st.markdown("""
If Gemini is unavailable, InsightPress uses local rules and statistical summaries.

Get a free key → [ai.google.dev](https://ai.google.dev)

Add it to your `.env` file:
```
GOOGLE_API_KEY=your_key_here
```
    """)
    st.markdown("---")
    st.caption("Built with ❤️ using Streamlit + Gemini AI")

# ── File upload section ────────────────────────────────────
st.markdown("""
<div class="section-header">
    📁 Upload Your Data
</div>
""", unsafe_allow_html=True)

st.info("💡 **Tip:** Don't have a dataset? Download the **sample CSV** from the sidebar to get started instantly.")
if os.getenv('GOOGLE_API_KEY'):
    st.caption('Gemini is enabled. Dataset profiles and small samples may be sent to Google to generate chart explanations and summaries.')

uploaded_file = st.file_uploader(
    "Choose a CSV file to analyze", 
    type=["csv"],
    help="Upload your dataset to get started with automated analysis"
)


if uploaded_file:
    dataset_id = sha256(uploaded_file.getbuffer()).hexdigest()
    if st.session_state.get('dataset_id') != dataset_id:
        for key in ('dataframe', 'profile', 'chart_plan', 'chart_infos',
                    'chart_narrations', 'forecast_result', 'narrative', 'pdf_bytes',
                    'forecast_date', 'forecast_target'):
            st.session_state.pop(key, None)
        st.session_state['dataset_id'] = dataset_id

    if 'dataframe' not in st.session_state:
        try:
            df = pd.read_csv(uploaded_file)
        except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
            st.error(f"Could not read this CSV: {error}")
            st.stop()
        if df.empty:
            st.error("The CSV must contain at least one data row.")
            st.stop()
        st.session_state['dataframe'] = df
    df = st.session_state['dataframe']
    st.markdown("""
    <div class="success-box">
        ✅ CSV uploaded successfully! Starting automated analysis...
    </div>
    """, unsafe_allow_html=True)

    # 1. Data Profiling
    st.markdown("""
    <div class="section-header">
        📊 Data Profiling & Analysis
    </div>
    """, unsafe_allow_html=True)
    
    with st.spinner("🔍 Analyzing your data structure and patterns..."):
        try:
            if 'profile' not in st.session_state:
                st.session_state['profile'] = profile_data(df)
            profile_json, profile_summary = st.session_state['profile']
        except Exception as e:
            st.error(f"Error during data profiling: {e}")
            st.stop()
        
        # Display key metrics in cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(df)}</div>
                <div class="metric-label">Total Rows</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(df.columns)}</div>
                <div class="metric-label">Columns</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            numeric_cols = len(df.select_dtypes(include='number').columns)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{numeric_cols}</div>
                <div class="metric-label">Numeric Columns</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            missing_pct = round((df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100, 1)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{missing_pct}%</div>
                <div class="metric-label">Missing Data</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Show detailed profile in expander
        with st.expander("📋 Detailed Data Profile", expanded=False):
            st.json(profile_summary)

    # 2. Chart Planning (via Gemini prompt)
    st.markdown("""
    <div class="section-header">
        📈 Chart Planning & Visualization
    </div>
    """, unsafe_allow_html=True)
    
    with st.spinner("🎯 Selecting the most insightful charts for your data..."):
        try:
            if 'chart_plan' not in st.session_state:
                st.session_state['chart_plan'] = plan_charts(profile_json, profile_summary)
            chart_plan = st.session_state['chart_plan']
            if chart_plan:
                st.success(f"✅ {len(chart_plan)} charts planned successfully.")
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "quota" in err_str.lower():
                st.warning(
                    "⚠️ **Gemini API Quota Exhausted** — Running in offline mode with rule-based chart planning. "
                    "AI narrations will also use statistical summaries instead. "
                    "To restore AI features: get a new API key at [ai.google.dev](https://ai.google.dev) and update your `.env` file."
                )
                from modules.chart_planner import _rule_based_plan
                chart_plan = _rule_based_plan(profile_summary)
            else:
                st.error(f"Error planning charts: {e}")
                chart_plan = []
        
        # Display chart recommendations
        st.markdown("**🎨 AI-Recommended Visualizations:**")
        for i, chart in enumerate(chart_plan, 1):
            chart_type = chart.get('type', 'Unknown')
            columns = chart.get('columns', [])
            rationale = chart.get('rationale', 'No rationale provided')
            
            st.markdown(f"""
            <div style="background: white; padding: 1rem; border-radius: 8px; border-left: 4px solid #667eea; margin: 0.5rem 0;">
                <strong>Chart {i}: {escape(chart_type)}</strong><br>
                <small>📊 Columns: {escape(', '.join(columns)) if columns else 'Auto-selected'}</small><br>
                <small>💡 Why: {escape(rationale)}</small>
            </div>
            """, unsafe_allow_html=True)

    with st.spinner("🎨 Generating beautiful visualizations..."):
        try:
            if 'chart_infos' not in st.session_state:
                st.session_state['chart_infos'] = build_charts(df, chart_plan)
            chart_infos = st.session_state['chart_infos']
        except Exception as e:
            st.error(f"Error building visualizations: {e}")
            chart_infos = []
        
        # Display charts in a grid with enhanced styling
        st.markdown("**📊 Generated Visualizations:**")
        for i, chart in enumerate(chart_infos):
            # Chart header
            st.markdown(f"""
            <div style="display: flex; align-items: center; margin-bottom: 1rem;">
                <h3 style="margin: 0; color: #667eea;">📈 {escape(chart['title'])}</h3>
                <div style="margin-left: auto; background: linear-gradient(135deg, #667eea, #764ba2); color: white; padding: 0.5rem 1rem; border-radius: 20px; font-size: 0.8rem; font-weight: 600;">
                    Chart {i+1}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Chart content in columns
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown("""
                <div class="chart-container">
                """, unsafe_allow_html=True)
                st.image(chart["img_path"], use_column_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #f8f9fa, #e9ecef); padding: 1.5rem; border-radius: 10px; border-left: 4px solid #667eea; height: fit-content;">
                    <h4 style="margin: 0 0 1rem 0; color: #667eea;">📊 Chart Details</h4>
                    <p style="margin: 0.5rem 0;"><strong>Type:</strong> {escape(chart.get('type', 'Unknown'))}</p>
                    <p style="margin: 0.5rem 0;"><strong>Columns:</strong> {escape(', '.join(chart.get('columns', [])))}</p>
                    <p style="margin: 0.5rem 0;"><strong>Status:</strong> ✅ Generated</p>
                </div>
                """, unsafe_allow_html=True)

    # 4. Generate narrations for each chart (on demand, cached in session)
    st.markdown("""
    <div class="section-header">
        📝 AI-Generated Chart Explanations
    </div>
    """, unsafe_allow_html=True)
    
    if 'chart_narrations' not in st.session_state:
        st.session_state['chart_narrations'] = None
    if st.button("🤖 Generate AI Explanations") or st.session_state['chart_narrations'] is None:
        st.session_state.pop('pdf_bytes', None)
        with st.spinner("🧠 AI is analyzing your charts and generating insights..."):
            narrs = []
            for chart in chart_infos:
                try:
                    narrs.append(narrate_chart(chart, df))
                except Exception as e:
                    narrs.append(f"Could not generate narration: {e}")
            st.session_state['chart_narrations'] = narrs

    chart_narrations = st.session_state['chart_narrations'] or []
    for i, (chart, narration) in enumerate(zip(chart_infos, chart_narrations)):
        st.markdown(f"""
        <div style="background: white; padding: 1.5rem; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin: 1rem 0; border-left: 4px solid #f093fb;">
            <h4>📊 {escape(chart['title'])}</h4>
            <p style="color: #666; line-height: 1.6;">{escape(narration)}</p>
        </div>
        """, unsafe_allow_html=True)

    # 4. Time-Series Forecasting with user controls
    st.markdown("""
    <div class="forecast-section">
        <h2 style="color: white; margin: 0 0 1rem 0;">🔮 Time Series Forecasting</h2>
        <p style="color: rgba(255,255,255,0.9); margin: 0;">Choose your forecasting method and parameters, or let AI auto-detect the best settings.</p>
    </div>
    """, unsafe_allow_html=True)
    
    if 'forecast_result' not in st.session_state:
        st.session_state['forecast_result'] = None

    with st.expander("⚙️ Forecast Settings", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            date_col = st.selectbox(
                "📅 Date Column", 
                options=[c for c in df.columns if c in df.columns], 
                index=(list(df.columns).index('date') if 'date' in df.columns else 0),
                key='forecast_date',
                help="Select the column containing date/time information"
            )
            numeric_cols = list(df.select_dtypes(include='number').columns)
            target_col = st.selectbox(
                "📊 Target Column", 
                options=numeric_cols if numeric_cols else [''], 
                index=(numeric_cols.index('cases') if 'cases' in numeric_cols else 0 if numeric_cols else 0),
                key='forecast_target',
                help="Select the numeric column you want to forecast"
            )
        with col2:
            method = st.selectbox(
                "🤖 Forecasting Method", 
                options=["Prophet", "ARIMA", "ML"], 
                index=0,
                help="Prophet: Best for seasonal data | ARIMA: Traditional time series | ML: Machine learning approach"
            )
            horizon = st.slider(
                "📈 Forecast Horizon (days)", 
                min_value=14, 
                max_value=365, 
                value=90, 
                step=7,
                help="How many days into the future to forecast"
            )

    if st.button("🚀 Run Forecast"):
        st.session_state.pop('narrative', None)
        st.session_state.pop('pdf_bytes', None)
        with st.spinner("🔮 Running advanced forecasting algorithms..."):
            try:
                st.session_state['forecast_result'] = forecast_series(
                    df,
                    chart_plan,
                    horizon_days=horizon,
                    date_col=date_col,
                    target_col=target_col if target_col else None,
                    method=method.lower(),
                )
            except Exception as e:
                st.error(f"Forecasting error: {e}")
                st.session_state['forecast_result'] = None

    forecast_result = st.session_state['forecast_result']
    if forecast_result:
        st.markdown("**📈 Forecast Results:**")
        
        # Display forecast metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            mape_display = format_error_rate(forecast_result.get('mape'))
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{mape_display}</div>
                <div class="metric-label">In-sample MAPE</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            smape_display = format_error_rate(forecast_result.get('smape'))
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{smape_display}</div>
                <div class="metric-label">In-sample SMAPE</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            method_used = forecast_result.get('method', 'Unknown')
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{method_used.upper()}</div>
                <div class="metric-label">Method Used</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Display forecast plot
        st.image(forecast_result['forecast_plot'], caption="**🔮 Time Series Forecast**", use_column_width=True)
        
        # Display explanation
        if forecast_result.get('explanation'):
            st.markdown(f"""
            <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 8px; margin: 1rem 0;">
                <h4>💡 Forecast Analysis</h4>
                <p>{escape(forecast_result['explanation'])}</p>
            </div>
            """, unsafe_allow_html=True)

    # 5. Executive summary and PDF report
    st.markdown("""
    <div class="section-header">
        📋 Executive Summary Generation
    </div>
    """, unsafe_allow_html=True)
    
    generate_summary = st.button("📝 Generate Executive Summary")
    st.markdown("### 📄 PDF Report Generation")
    generate_pdf = st.button("📄 Generate Professional PDF Report")

    if generate_summary or (generate_pdf and not st.session_state.get('narrative')):
        st.session_state.pop('pdf_bytes', None)
        with st.spinner("🧠 AI is crafting a comprehensive executive summary..."):
            try:
                st.session_state['narrative'] = generate_narrative(profile_summary, chart_plan, forecast_result)
            except Exception as e:
                st.error(f"Error generating narrative: {e}")
                st.session_state['narrative'] = None
    narrative = st.session_state.get('narrative')
    if narrative:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 10px; margin: 1rem 0;">
            <h3 style="color: white; margin: 0 0 1rem 0;">📋 Executive Summary</h3>
            <div style="background: rgba(255,255,255,0.1); padding: 1.5rem; border-radius: 8px; line-height: 1.6;">
                {escape(narrative)}
            </div>
        </div>
        """, unsafe_allow_html=True)

    if generate_pdf and narrative:
        with st.spinner("📋 Composing your professional report..."):
            try:
                st.session_state['pdf_bytes'] = compose_pdf(
                    cover_title="InsightPress - Automated Data-to-Insight PDF",
                    data_profile=profile_summary,
                    chart_infos=chart_infos,
                    chart_narrations=chart_narrations,
                    forecast=forecast_result,
                    narrative=narrative
                )
            except Exception as e:
                st.session_state.pop('pdf_bytes', None)
                st.error(f"Error generating PDF: {e}")

    pdf_bytes = st.session_state.get('pdf_bytes')
    if pdf_bytes:
        st.success("PDF report generated successfully.")
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download PDF Report",
                data=pdf_bytes,
                file_name="insightpress_report.pdf",
                mime="application/pdf",
            )
        with col2:
            bucket_name = os.getenv('INSIGHTPRESS_S3_BUCKET')
            if bucket_name and st.button("☁️ Upload to S3"):
                with st.spinner("Uploading to AWS S3..."):
                    obj_name = f"insightpress_report_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex}.pdf"
                    success, msg = upload_to_s3(pdf_bytes, bucket_name, obj_name)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)

# Close main container
st.markdown("""
</div>
""", unsafe_allow_html=True)
