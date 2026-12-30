import os
import joblib
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)

app = FastAPI(title="AI-Driven Smart POS API", version="1.0")

@app.get("/")
def health_check():
    return {"status": "Smart POS AI Backend is Running!"}

@app.get("/products")
def get_products():
    with engine.connect() as conn:
        df = pd.read_sql("SELECT * FROM products ORDER BY product_id", conn)
    return df.to_dict(orient="records")

@app.get("/ai/segments")
def get_customer_segments():
    with engine.connect() as conn:
        df = pd.read_sql(
            "SELECT rfm_segment, COUNT(*) AS count FROM customers GROUP BY rfm_segment",
            conn,
        )
    return df.to_dict(orient="records")

@app.get("/ai/anomalies")
def get_anomalies():
    with engine.connect() as conn:
        df = pd.read_sql(
            "SELECT * FROM anomaly_logs ORDER BY anomaly_score ASC LIMIT 20",
            conn,
        )
    return df.to_dict(orient="records")

@app.get("/ai/recommend/{product_name}")
def recommend_products(product_name: str):
    rules = joblib.load("ml_pipeline/saved_models/market_basket_rules.pkl")
    matched = rules[rules["antecedents"].apply(lambda x: product_name in x)]
    if matched.empty:
        return {"product": product_name, "recommendations": []}
    recs = []
    for _, row in matched.head(3).iterrows():
        recs.extend(list(row["consequents"]))
    return {"product": product_name, "recommendations": list(set(recs))}


from google import genai
from pydantic import BaseModel

class CopilotQuery(BaseModel):
    question: str

SCHEMA_INFO = """
Tables in PostgreSQL:
- products(product_id, name, category, price, stock_qty, reorder_level)
- customers(customer_id, name, phone, rfm_segment)
- transactions(transaction_id, customer_id, total_amount, discount_amount, payment_method, transaction_date)
- transaction_items(item_id, transaction_id, product_id, quantity, unit_price)
- anomaly_logs(anomaly_id, transaction_id, anomaly_score, reason)
"""

@app.post("/ai/copilot")
def ask_genai_copilot(req: CopilotQuery):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY missing in .env")

    client = genai.Client(api_key=api_key)
    prompt = f"""You are a PostgreSQL expert. Convert the user's question into a single safe SQL SELECT query using this schema:
    {SCHEMA_INFO}
    Return ONLY the raw SQL query without markdown or backticks.
    Question: {req.question}"""

    response = client.models.generate_content(model="gemini-3.8-flash", contents=prompt)
    sql_query = response.text.strip().replace("```sql", "").replace("```", "").strip()

    if not sql_query.upper().startswith("SELECT"):
        raise HTTPException(status_code=400, detail="Only SELECT queries are allowed.")

    with engine.connect() as conn:
        df = pd.read_sql(sql_query, conn)
    return {"question": req.question, "sql_generated": sql_query, "result": df.to_dict(orient="records")}

@app.get("/ai/sales-forecast")
def get_sales_forecast():
    with engine.connect() as conn:
        df = pd.read_sql(
            """
            SELECT DATE(transaction_date) AS date, SUM(total_amount) AS revenue
            FROM transactions
            GROUP BY DATE(transaction_date)
            ORDER BY date DESC LIMIT 30
            """,
            conn,
        )
    df = df.sort_values("date")
    # Simple moving-average + trend projection for 7-day forecast display
    avg_rev = float(df["revenue"].tail(7).mean())
    last_date = pd.to_datetime(df["date"].max())
    forecast = [
        {"date": str((last_date + pd.Timedelta(days=i)).date()), "forecast": round(avg_rev * (1 + 0.02 * i), 2)}
        for i in range(1, 8)
    ]
    return {"history": df.to_dict(orient="records"), "forecast": forecast}


from typing import List

class BillItem(BaseModel):
    product_id: int
    quantity: int

class BillRequest(BaseModel):
    customer_id: int = 1
    payment_method: str = "UPI"
    items: List[BillItem]

@app.post("/billing/create")
def create_bill(bill: BillRequest):
    if not bill.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    low_stock_alerts = []
    with engine.begin() as conn:  # ACID Transaction: sarv ektra save hoil kinva rollback hoil
        subtotal = 0.0
        verified_items = []

        for item in bill.items:
            prod = conn.execute(
                text("SELECT name, price, stock_qty, reorder_level FROM products WHERE product_id = :pid"),
                {"pid": item.product_id},
            ).fetchone()
            if not prod:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
            if prod.stock_qty < item.quantity:
                raise HTTPException(status_code=400, detail=f"Insufficient stock for {prod.name}")

            subtotal += float(prod.price) * item.quantity
            verified_items.append((item.product_id, item.quantity, float(prod.price), prod.name, prod.stock_qty - item.quantity, prod.reorder_level))

        tax = round(subtotal * 0.05, 2)
        total = round(subtotal + tax, 2)

        tx_id = conn.execute(
            text("""
                INSERT INTO transactions (customer_id, total_amount, discount_amount, tax_amount, payment_method)
                VALUES (:cid, :tot, 0, :tax, :pm) RETURNING transaction_id
            """),
            {"cid": bill.customer_id, "tot": total, "tax": tax, "pm": bill.payment_method},
        ).scalar()

        for pid, qty, price, name, new_stock, reorder in verified_items:
            conn.execute(
                text("INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price) VALUES (:tid, :pid, :q, :up)"),
                {"tid": tx_id, "pid": pid, "q": qty, "up": price},
            )
            conn.execute(
                text("UPDATE products SET stock_qty = :ns WHERE product_id = :pid"),
                {"ns": new_stock, "pid": pid},
            )
            if new_stock <= reorder:
                low_stock_alerts.append(f"{name} (Stock: {new_stock})")

    return {"transaction_id": tx_id, "total_amount": total, "low_stock_alerts": low_stock_alerts}


from api.post import router as post_router
app.include_router(post_router)