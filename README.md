<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=200&section=header&text=InsightPress&fontSize=60&fontAlignY=35&desc=Automated%20Data-to-Insight%20Platform&descAlignY=55&descAlign=50" />

  <p align="center">
    <strong>A student project for CSV analysis, forecasting, and PDF reporting</strong>
  </p>

  <p align="center">
    <a href="#features">✨ Features</a> •
    <a href="#demo">🎥 Demo</a> •
    <a href="#installation">⚙️ Installation</a> •
    <a href="#usage">💡 Usage</a> •
    <a href="#tech-stack">🛠️ Tech Stack</a>
  </p>

  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.8+-blue.svg?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
    <img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas">
    <img src="https://img.shields.io/badge/AI%20Powered-Gradient?style=for-the-badge&logo=openai&logoColor=white" alt="AI">
  </p>
</div>

<br />

## Demo

**[Open InsightPress](https://insightpress-harsha.streamlit.app/)**

Upload a CSV or load the bundled retail sales dataset to try the deployed app.

- Preview the dataset and inspect missing values, duplicate rows, and column types.
- Explore generated charts and download a PDF with the dataset profile, charts, and an executive summary.
- Run time-series forecasts with Prophet, ARIMA, or gradient boosting and export the predictions as CSV.

The public demo uses local analysis and summaries. The deployed source is on the [`streamlit-deploy` branch](https://github.com/1215harsha/InsightPress/tree/streamlit-deploy).

## 🌟 Overview

I built InsightPress as a student project to practice taking a dataset from raw CSV to a report someone else can read. I wanted one place to check data quality, explore charts, try a forecast, and export the results.

Working on the project gave me hands-on experience with pandas, time-series forecasting, PDF generation, and deploying a Python app on Streamlit Community Cloud.

---

## ✨ Key Features

- 📊 **Automated Data Profiling:** Instantly analyze row counts, missing data, and column types.
- **Chart suggestions:** Generate charts from the dataset profile, with optional Gemini assistance.
- 🎨 **Beautiful Visualizations:** Generates high-quality, aesthetically pleasing charts and graphs.
- 📝 **AI Narratives & Explanations:** Get human-readable explanations for every chart generated.
- 🔮 **Advanced Forecasting:** Time-series forecasting using Prophet, ARIMA, or ML models with auto-detection.
- 📄 **One-Click PDF Reports:** Compose all insights, charts, and forecasts into a professional executive summary.
- **Streamlit workspace:** Separate views for data preview, charts, forecasting, and PDF reports.

---

## 🛠️ Tech Stack

| Component | Technology |
| --- | --- |
| **Frontend** | Streamlit, custom CSS |
| **Data Processing** | Pandas, NumPy |
| **Visualization** | Matplotlib |
| **AI/ML Engine** | Prophet, ARIMA, Scikit-Learn |
| **Generative AI** | Google Gemini |
| **Export** | fpdf2 |

---

## 🚀 Getting Started

### Prerequisites
Use Python 3.11–3.14 and create a fresh virtual environment on your machine.

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/1215harsha/InsightPress.git
cd InsightPress
```

2. **Create and activate a virtual environment on Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, run `python3 -m venv .venv` and `source .venv/bin/activate`.

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Enable Gemini (optional):**
Create a `.env` file in the project root and add your Gemini API key:
```env
# Example .env file
GOOGLE_API_KEY=your_key_here
```

Without a key, InsightPress generates reports locally using rule-based charts and statistical summaries.
Gemini defaults to `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` to override it.
Gemini is opt-in for each dataset. Enabling it sends profile information and small samples for chart explanations.

For Streamlit Community Cloud, use `app.py` as the entry point. Enter `GOOGLE_API_KEY` in the app's Secrets settings if you want to make Gemini available. S3 uploads require `INSIGHTPRESS_S3_BUCKET` and AWS credentials for that bucket.

### Running the Application

```bash
streamlit run app.py
```

Visit `http://localhost:8501` in your browser to experience InsightPress!

---

## 💡 How to Use

1. Upload a CSV or choose the bundled sample dataset.
2. In **Overview**, inspect the rows, column types, missing values, and duplicate rows.
3. In **Charts**, select a visualization and request an explanation if you need one.
4. In **Forecast**, select a date, value, model, and horizon. Download the forecast values as a CSV.
5. In **Report**, enter a title, generate the report, then download the PDF. A completed forecast is included automatically.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/1215harsha/InsightPress/issues).

---

<div align="center">
  <p>Built with ❤️ for Data Enthusiasts</p>
</div>
