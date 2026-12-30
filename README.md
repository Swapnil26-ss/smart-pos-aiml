# 🛒 AI-Driven Smart POS Decision Support System

An end-to-end **Data Science, AIML, & GenAI** retail decision support system built with **PostgreSQL, FastAPI, Scikit-Learn, TensorFlow (LSTM), XGBoost, Gemini GenAI, and Streamlit**.

## 🚀 Key Features
- **PostgreSQL (No CSV):** Normalized 6-table relational schema with 3,000+ transactions.
- **Customer Segmentation:** RFM Analysis + K-Means Clustering (`Silhouette Score: 0.2957`).
- **Product Recommendation:** Market Basket Analysis using FP-Growth (`mlxtend`).
- **Demand Forecasting:** LSTM (Deep Learning) vs. XGBoost comparison.
- **Anomaly Detection:** Isolation Forest flagging suspicious/high-volume bills.
- **GenAI Business Copilot:** Natural Language to SQL (Text-to-SQL) using Google Gemini API.
- **Interactive UI:** Streamlit + Custom HTML/CSS Glassmorphism + Plotly charts.

## 🛠️ How to Run Locally
1. Activate virtual environment: `.\venv\Scripts\Activate.ps1`
2. Start FastAPI backend: `uvicorn api.main:app --reload`
3. Start Streamlit UI: `streamlit run dashboard/app.py`
4. Run tests: `python -m pytest`