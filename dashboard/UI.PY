import io
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from reportlab.pdfgen import canvas

API_URL = "http://127.0.0.1:8000"
st.set_page_config(page_title="Smart POS | Command Center", page_icon="🛍️", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--ink:#eaf0fa;--muted:#91a0b8;--line:rgba(166,185,220,.13);--panel:rgba(17,27,45,.82);--blue:#77a9ff;--mint:#66e0bd}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:radial-gradient(ellipse at 6% 0%,rgba(34,76,133,.28),transparent 34%),radial-gradient(ellipse at 92% 12%,rgba(40,107,103,.16),transparent 30%),#080e18;color:var(--ink)}
[data-testid="stHeader"]{background:transparent}.block-container{max-width:1500px;padding-top:2.1rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#0b1320;border-right:1px solid var(--line)}
.eyebrow{color:#89a8d9;font-size:.72rem;font-weight:700;letter-spacing:.17em;text-transform:uppercase}
.hero{padding:1.5rem 1.75rem;border:1px solid var(--line);border-radius:22px;background:linear-gradient(115deg,rgba(24,44,72,.95),rgba(16,31,48,.76));margin-bottom:1.35rem;position:relative;overflow:hidden;animation:fadeInUp .6s ease-out both}
.hero:after{content:'';position:absolute;right:-50px;top:-130px;width:300px;height:300px;border-radius:50%;border:1px solid rgba(119,169,255,.16);box-shadow:0 0 0 35px rgba(119,169,255,.035),0 0 0 75px rgba(119,169,255,.025)}
.hero h1{font-family:Manrope,sans-serif;font-size:2rem;letter-spacing:-.045em;margin:.45rem 0}.hero p{color:var(--muted);margin:0}
.kpi{height:100%;padding:1.15rem 1.2rem;border-radius:17px;border:1px solid var(--line);background:linear-gradient(145deg,rgba(24,37,57,.94),rgba(14,24,39,.96));box-shadow:0 12px 32px rgba(0,0,0,.14);animation:fadeInUp .6s ease-out both;transition:.25s ease}
.kpi:hover{transform:translateY(-5px);border-color:rgba(119,169,255,.45);box-shadow:0 16px 36px rgba(56,189,248,.18)}
.kpi-top{display:flex;align-items:center;justify-content:space-between;color:var(--muted);font-size:.78rem;font-weight:600}.kpi-icon{width:32px;height:32px;border-radius:10px;display:grid;place-items:center;background:rgba(119,169,255,.12);font-size:1rem}.kpi-value{font:800 1.8rem Manrope,sans-serif;letter-spacing:-.05em;margin-top:.7rem;color:#f2f6fc}.kpi-note{font-size:.72rem;color:#71829c;margin-top:.2rem}
.section-head{font:700 1.07rem Manrope,sans-serif;color:#e9eff8;letter-spacing:-.02em;margin:.5rem 0 .15rem}.section-sub{color:#8190a7;font-size:.8rem;margin-bottom:.8rem}
[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)!important}
.stButton>button,.stDownloadButton>button{border-radius:10px;border:1px solid rgba(119,169,255,.3);background:linear-gradient(135deg,#3568b4,#254b85);color:#fff;font-weight:700;transition:.18s ease}.stButton>button:hover,.stDownloadButton>button:hover{border-color:#8db7ff;transform:translateY(-1px);color:#fff}
.stTextInput input,.stSelectbox div[data-baseweb="select"],.stNumberInput input{background:#111c2c;border-color:var(--line);border-radius:10px}
[data-testid="stMetric"]{background:var(--panel);padding:1rem;border:1px solid var(--line);border-radius:15px}
hr{border-color:var(--line)}
.ai-badge{display:inline-flex;align-items:center;gap:8px;padding:4px 12px;border-radius:999px;font-size:.72rem;font-weight:700;background:rgba(102,224,189,.12);color:#66e0bd;border:1px solid rgba(102,224,189,.3);margin-bottom:8px}
.ai-dot{width:8px;height:8px;border-radius:50%;background:#66e0bd;animation:aiPulse 1.8s infinite}
@keyframes fadeInUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
@keyframes aiPulse{0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(102,224,189,.7)}50%{opacity:.7;box-shadow:0 0 0 8px rgba(102,224,189,0)}}
@media(max-width:700px){.hero h1{font-size:1.55rem}.block-container{padding:1.2rem 1rem}}
</style>
""", unsafe_allow_html=True)

def api_get(path):
    try:
        response = requests.get(f"{API_URL}{path}", timeout=8)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        st.error(f"Could not load {path}. Check that the Smart POS API is running at {API_URL}. ({exc})")
        return None

def api_post(path, payload):
    try:
        response = requests.post(f"{API_URL}{path}", json=payload, timeout=45)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        st.error(f"Request failed. Please check the API and try again. ({exc})")
        return None

def money(value):
    return f"₹{float(value):,.0f}"

def hero(kicker, title, subtitle):
    st.markdown(f'<div class="hero"><div class="ai-badge"><span class="ai-dot"></span>AI ENGINE LIVE</div><div class="eyebrow">{kicker}</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def kpi(col, label, value, icon, note):
    col.markdown(f'<div class="kpi"><div class="kpi-top"><span>{label}</span><span class="kpi-icon">{icon}</span></div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

def chart_style(fig, height=340):
    fig.update_layout(template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="DM Sans", color="#aab8cc", size=12), margin=dict(l=8,r=8,t=20,b=8),
                      legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="left",x=0),
                      xaxis=dict(showgrid=False,zeroline=False), yaxis=dict(gridcolor="rgba(166,185,220,.10)",zeroline=False))
    return fig

if "role" not in st.session_state: st.session_state.role = None
if "cart" not in st.session_state: st.session_state.cart = []

if st.session_state.role is None:
    hero("SMART POS · INTELLIGENCE PLATFORM", "A clearer view of your business.", "Sign in to access your live retail workspace.")
    left, center, right = st.columns([1,1.05,1])
    with center:
        with st.container(border=True):
            st.markdown("### Welcome back")
            st.caption("Choose your workspace and sign in with your account.")
            username = st.text_input("Username", placeholder="manager1 or cashier1")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            if st.button("Sign in  →", use_container_width=True):
                credentials = {"manager1":"Manager", "cashier1":"Cashier"}
                passwords = {"manager1":"manager123", "cashier1":"cashier123"}
                if username in credentials and password == passwords[username]:
                    st.session_state.role = credentials[username]
                    st.rerun()
                else: st.error("Those credentials did not match. Please try again.")
            st.caption("Demo access: manager1 / manager123 · cashier1 / cashier123")
    st.stop()

with st.sidebar:
    st.markdown("## 🛍️ Smart POS")
    st.caption("RETAIL INTELLIGENCE")
    st.markdown("---")
    st.success(f"Signed in · {st.session_state.role}")
    st.caption(datetime.now().strftime("%A, %d %B %Y"))
    if st.button("Log out", use_container_width=True):
        st.session_state.role = None
        st.rerun()

if st.session_state.role == "Manager":
    hero("MANAGER WORKSPACE · LIVE OVERVIEW", "Business at a glance.", "Sales performance, customer intelligence and inventory signals in one place.")
    with st.spinner("Loading your business overview…"):
        products = api_get("/products")
        segments = api_get("/ai/segments")
        anomalies = api_get("/ai/anomalies")
        sf = api_get("/ai/sales-forecast")
    if any(value is None for value in (products, segments, anomalies, sf)): st.stop()
    df_prod = pd.DataFrame(products)
    hist_df = pd.DataFrame(sf.get("history", []))
    fc_df = pd.DataFrame(sf.get("forecast", []))
    low_stock = int((df_prod["stock_qty"] <= df_prod["reorder_level"]).sum()) if not df_prod.empty else 0
    total_rev = pd.to_numeric(hist_df.get("revenue", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()
    latest = pd.to_numeric(hist_df.get("revenue", pd.Series(dtype=float)), errors="coerce").fillna(0).tail(7).sum()
    previous = pd.to_numeric(hist_df.get("revenue", pd.Series(dtype=float)), errors="coerce").fillna(0).iloc[-14:-7].sum()
    change = ((latest-previous)/previous*100) if previous else 0
    a,b,c,d=st.columns(4)
    kpi(a,"Revenue · 30 days",money(total_rev),"↗",f"{change:+.1f}% vs previous 7 days")
    kpi(b,"Products in catalog",f"{len(df_prod):,}","▦","Across your active inventory")
    kpi(c,"Need replenishment",f"{low_stock:,}","⚑","Items at or below reorder level")
    kpi(d,"Anomalies flagged",f"{len(anomalies):,}","⌁","Recent transactions reviewed")
    st.markdown("<br>",unsafe_allow_html=True)
    main, side=st.columns([1.65,1],gap="large")
    with main:
        st.markdown('<div class="section-head">Sales performance</div><div class="section-sub">30 days of actual revenue with a 7 day AI forecast</div>',unsafe_allow_html=True)
        if not hist_df.empty and {"date","revenue"}.issubset(hist_df.columns):
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=hist_df.date,y=hist_df.revenue,name="Actual revenue",mode="lines+markers",line=dict(color="#77a9ff",width=3),marker=dict(size=5),fill="tozeroy",fillcolor="rgba(119,169,255,.09)"))
            if not fc_df.empty and {"date","forecast"}.issubset(fc_df.columns): fig.add_trace(go.Scatter(x=fc_df.date,y=fc_df.forecast,name="AI forecast",mode="lines+markers",line=dict(color="#66e0bd",width=3,dash="dot"),marker=dict(size=6)))
            fig.update_yaxes(tickprefix="₹",tickformat="~s")
            st.plotly_chart(chart_style(fig),use_container_width=True,config={"displayModeBar":False})
        else: st.info("Sales history will appear when transactions are available.")
    with side:
        st.markdown('<div class="section-head">Customer segments</div><div class="section-sub">Your shoppers, grouped by RFM behavior</div>',unsafe_allow_html=True)
        seg_df=pd.DataFrame(segments)
        if not seg_df.empty and {"rfm_segment","count"}.issubset(seg_df.columns):
            fig=px.pie(seg_df,names="rfm_segment",values="count",hole=.69,color_discrete_sequence=["#77a9ff","#66e0bd","#f2bb75","#ad91f2","#f17f98"])
            fig.update_traces(textposition="outside",textinfo="label+percent",hole=.69,marker=dict(line=dict(color="#101a29",width=3)))
            st.plotly_chart(chart_style(fig,340),use_container_width=True,config={"displayModeBar":False})
        else: st.info("Customer segments will appear when customer data is available.")
    low_df=df_prod[df_prod.stock_qty<=df_prod.reorder_level].copy() if not df_prod.empty else pd.DataFrame()
    with st.expander(f"⚑  Inventory attention · {low_stock} items",expanded=low_stock>0):
        if low_df.empty: st.success("All products are above their reorder level.")
        else: st.dataframe(low_df[[col for col in ["name","category","stock_qty","reorder_level"] if col in low_df.columns]].rename(columns={"name":"Product","category":"Category","stock_qty":"In stock","reorder_level":"Reorder at"}),hide_index=True,use_container_width=True)
    st.markdown('<div class="section-head">Business copilot</div><div class="section-sub">Ask a question about sales, products or customers in plain English</div>',unsafe_allow_html=True)
    with st.container(border=True):
        q=st.text_input("Your question",placeholder="Which 5 products have the lowest stock?",label_visibility="collapsed")
        if st.button("✦  Ask the copilot") and q:
            with st.spinner("Finding an answer…"):
                res=api_post("/ai/copilot",{"question":q})
            if res:
                st.markdown("**Answer**")
                result=pd.DataFrame(res.get("result",[]))
                if result.empty: st.info("The query returned no rows.")
                else: st.dataframe(result,hide_index=True,use_container_width=True)
                with st.expander("View generated SQL"): st.code(res.get("sql_generated",""),language="sql")
else:
    hero("CASHIER WORKSPACE · POINT OF SALE", "A smoother checkout.", "Build a customer order and get helpful product pairings as you go.")
    products=api_get("/products")
    if products is None: st.stop()
    prod_map={p["name"]:float(p["price"]) for p in products}
    left,right=st.columns([1.15,1],gap="large")
    with left:
        st.markdown('<div class="section-head">Add items</div><div class="section-sub">Select a product to add it to this order</div>',unsafe_allow_html=True)
        with st.container(border=True):
            if prod_map:
                selected=st.selectbox("Product",list(prod_map.keys()),label_visibility="collapsed")
                st.markdown(f"**{selected}** &nbsp; · &nbsp; {money(prod_map[selected])} each")
                qty=st.number_input("Quantity",min_value=1,max_value=20,value=1,step=1)
                if st.button("＋  Add to order",use_container_width=True):
                    found=next((item for item in st.session_state.cart if item["Product"]==selected),None)
                    if found: found["Qty"]+=qty; found["Total"]=found["Qty"]*found["Price"]
                    else: st.session_state.cart.append({"Product":selected,"Qty":qty,"Price":prod_map[selected],"Total":qty*prod_map[selected]})
                    st.rerun()
            else: st.info("There are no products available to sell.")
        if prod_map:
            rec=api_get(f"/ai/recommend/{requests.utils.quote(selected,safe='')}")
            if rec is not None:
                st.markdown('<div class="section-head">Often bought together</div><div class="section-sub">AI product pairings for this item</div>',unsafe_allow_html=True)
                recommendations=rec.get("recommendations",[])
                if recommendations:
                    st.success("✦  " + "　 ·　 ".join(recommendations))
                else: st.caption("No product pairing suggestions for this item yet.")
    with right:
        st.markdown('<div class="section-head">Current order</div><div class="section-sub">Review the items before checkout</div>',unsafe_allow_html=True)
        if st.session_state.cart:
            cart_df=pd.DataFrame(st.session_state.cart)
            st.dataframe(cart_df[["Product","Qty","Price","Total"]].rename(columns={"Product":"Product","Qty":"Qty","Price":"Each","Total":"Subtotal"}),hide_index=True,use_container_width=True,column_config={"Each":st.column_config.NumberColumn(format="₹%.2f"),"Subtotal":st.column_config.NumberColumn(format="₹%.2f")})
            grand_total=float(cart_df.Total.sum())
            with st.container(border=True):
                st.caption(f"{int(cart_df.Qty.sum())} items")
                st.markdown(f"### Order total　{money(grand_total)}")
            buf=io.BytesIO(); pdf=canvas.Canvas(buf)
            pdf.setFillColorRGB(.06,.11,.18);pdf.rect(0,730,612,112,fill=1,stroke=0)
            pdf.setFillColorRGB(1,1,1);pdf.setFont("Helvetica-Bold",19);pdf.drawString(48,795,"SMART POS")
            pdf.setFont("Helvetica",10);pdf.drawString(48,775,"CUSTOMER INVOICE  ·  "+datetime.now().strftime("%d %b %Y, %I:%M %p"))
            pdf.setFillColorRGB(.1,.14,.2);pdf.setFont("Helvetica-Bold",10);pdf.drawString(48,700,"ITEM");pdf.drawString(350,700,"QTY");pdf.drawString(430,700,"EACH");pdf.drawString(510,700,"TOTAL")
            y=675;pdf.setFont("Helvetica",10)
            for item in st.session_state.cart:
                pdf.drawString(48,y,str(item["Product"])[:44]);pdf.drawRightString(390,y,str(item["Qty"]));pdf.drawRightString(485,y,f"Rs. {item['Price']:.2f}");pdf.drawRightString(564,y,f"Rs. {item['Total']:.2f}");y-=25
            pdf.line(48,y-8,564,y-8);pdf.setFont("Helvetica-Bold",13);pdf.drawRightString(564,y-34,f"Grand total  Rs. {grand_total:.2f}");pdf.save()
            st.download_button("↓  Download invoice PDF",data=buf.getvalue(),file_name="smart-pos-invoice.pdf",mime="application/pdf",use_container_width=True)
            if st.button("Clear order",use_container_width=True): st.session_state.cart=[];st.rerun()
        else:
            with st.container(border=True):
                st.markdown("### Your order is ready to start")
                st.caption("Products you add will appear here with an item count and running total.")