<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=200&section=header&text=InsightPress&fontSize=60&fontAlignY=35&desc=Automated%20Data-to-Insight%20Platform&descAlignY=55&descAlign=50" />

  <p align="center">
    <strong>Transform Your Data into Beautiful Insights with AI-Powered Analysis & Forecasting 🚀</strong>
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

**InsightPress** is a next-generation, AI-driven data analytics platform designed to bridge the gap between raw data and actionable intelligence. Simply upload a CSV file, and watch as InsightPress automatically profiles your data, generates AI-recommended visualizations, crafts executive narratives, and builds predictive time-series forecasts. 

End your analysis by exporting a beautifully formatted, professional **PDF Report** with a single click.

---

## ✨ Key Features

- 📊 **Automated Data Profiling:** Instantly analyze row counts, missing data, and column types.
- 🤖 **AI Chart Planning:** Let AI decide the best ways to visualize your data based on statistical patterns.
- 🎨 **Beautiful Visualizations:** Generates high-quality, aesthetically pleasing charts and graphs.
- 📝 **AI Narratives & Explanations:** Get human-readable explanations for every chart generated.
- 🔮 **Advanced Forecasting:** Time-series forecasting using Prophet, ARIMA, or ML models with auto-detection.
- 📄 **One-Click PDF Reports:** Compose all insights, charts, and forecasts into a professional executive summary.
- 💎 **Stunning UI/UX:** Built with a modern glassmorphism design, floating elements, and a cyber-aesthetic layout.

---

## 🛠️ Tech Stack

| Component | Technology |
| --- | --- |
| **Frontend** | Streamlit, Custom CSS (Glassmorphism) |
| **Data Processing** | Pandas, NumPy |
| **Visualization** | Matplotlib, Seaborn |
| **AI/ML Engine** | Prophet, ARIMA, Scikit-Learn |
| **Generative AI** | LLM API Integration (Gemini/OpenAI) |
| **Export** | ReportLab / FPDF (PDF Compositor) |

---

## 🚀 Getting Started

### Prerequisites
Make sure you have Python 3.8+ installed.

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/1215harsha/InsightPress.git
cd InsightPress
```

2. **Create a virtual environment (Optional but recommended):**
```bash
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up Environment Variables:**
Create a `.env` file in the root directory and add your API keys:
```env
# Example .env file
AI_API_KEY=your_api_key_here
```

### Running the Application

```bash
streamlit run app.py
```

Visit `http://localhost:8501` in your browser to experience InsightPress!

---

## 💡 How to Use

1. **Upload Data:** Drag and drop your `.csv` file into the upload zone.
2. **Review Profile:** InsightPress automatically profiles your dataset.
3. **Generate Charts:** AI will plan and generate the most relevant charts for your data.
4. **Get Explanations:** Click "Generate AI Explanations" to get detailed narratives for each chart.
5. **Forecast (Optional):** Select a Date column and a Target column to run predictive forecasting.
6. **Export:** Click "Generate Professional PDF Report" to download your comprehensive analysis.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/1215harsha/InsightPress/issues).

---

<div align="center">
  <p>Built with ❤️ for Data Enthusiasts</p>
</div>
