import streamlit as st
import requests
import pandas as pd
import plotly.express as px

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Smart POS AI", page_icon="🛒", layout="wide")

# Custom HTML/CSS for Glassmorphism & Modern Look
st.markdown("""
<style>
    .main { background-color: #0e1117; color: #ffffff; }
    .kpi-card {
        background: linear-gradient(135deg, rgba(255,255,255,0.08), rgba(255,255,255,0.02));
        border: 1px solid rgba(255,255,255,0.15);
        border-radius: 15px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }
    .kpi-title { font-size: 14px; color: #a0aec0; margin-bottom: 5px; }
    .kpi-value { font-size: 28px; font-weight: bold; color: #38bdf8; }
    .header-banner {
        background: linear-gradient(90deg, #1e3a8a, #3b82f6);
        padding: 20px;
        border-radius: 12px;
        margin-bottom: 20px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="header-banner"><h1>🛒 AI-Driven Smart POS Decision Support System</h1></div>', unsafe_allow_html=True)

role = st.sidebar.radio("Select Role", ["Manager Dashboard", "Cashier POS"])

if role == "Manager Dashboard":
    # Fetch data from FastAPI
    products = requests.get(f"{API_URL}/products").json()
    segments = requests.get(f"{API_URL}/ai/segments").json()
    anomalies = requests.get(f"{API_URL}/ai/anomalies").json()

    df_prod = pd.DataFrame(products)
    low_stock = len(df_prod[df_prod["stock_qty"] <= df_prod["reorder_level"]])

    # Custom HTML KPI Cards
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="kpi-card"><div class="kpi-title">Total Products</div><div class="kpi-value">{len(df_prod)}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="kpi-card"><div class="kpi-title">Low Stock Alerts</div><div class="kpi-value" style="color:#f87171;">{low_stock}</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="kpi-card"><div class="kpi-title">Anomalies Detected</div><div class="kpi-value" style="color:#facc15;">{len(anomalies)}</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("👥 Customer Segments (K-Means RFM)")
        fig_seg = px.pie(pd.DataFrame(segments), names="rfm_segment", values="count", hole=0.4)
        st.plotly_chart(fig_seg, use_container_width=True)
    with col2:
        st.subheader("🚨 Top Anomaly Alerts (Isolation Forest)")
        st.dataframe(pd.DataFrame(anomalies)[["transaction_id", "anomaly_score", "reason"]].head(8), use_container_width=True)

    st.markdown("---")
    st.subheader("🤖 GenAI Business Copilot (Ask Anything in English)")
    q = st.text_input("Ask a question (e.g., Which 5 products have the lowest stock?):")
    if st.button("Ask AI") and q:
        res = requests.post(f"{API_URL}/ai/copilot", json={"question": q}).json()
        st.code(res.get("sql_generated", ""), language="sql")
        st.dataframe(pd.DataFrame(res.get("result", [])), use_container_width=True)

else:
    st.subheader("🧾 Cashier Billing & Live AI Recommendations")
    products = requests.get(f"{API_URL}/products").json()
    prod_names = [p["name"] for p in products]
    selected = st.selectbox("Select Product to Bill:", prod_names)
    if selected:
        rec = requests.get(f"{API_URL}/ai/recommend/{selected}").json()
        if rec["recommendations"]:
            st.success(f"💡 **Frequently Bought Together:** {', '.join(rec['recommendations'])}")
        else:
            st.info("No combo recommendations for this item yet.")

