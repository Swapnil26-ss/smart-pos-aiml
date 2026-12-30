import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def get_engine():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL not found in .env")
    return create_engine(db_url)

def load_transactions_df() -> pd.DataFrame:
    """Load transactions joined with customer info directly from PostgreSQL."""
    engine = get_engine()
    query = """
        SELECT
            t.transaction_id,
            t.customer_id,
            t.total_amount,
            t.discount_amount,
            t.payment_method,
            t.transaction_date
        FROM transactions t
        ORDER BY t.transaction_date ASC
    """
    return pd.read_sql(query, engine)

def load_basket_df() -> pd.DataFrame:
    """Load transaction line items with product names for Market Basket Analysis."""
    engine = get_engine()
    query = """
        SELECT
            ti.transaction_id,
            p.product_id,
            p.name AS product_name,
            p.category,
            ti.quantity,
            ti.unit_price
        FROM transaction_items ti
        JOIN products p ON ti.product_id = p.product_id
    """
    return pd.read_sql(query, engine)

def load_daily_sales_df() -> pd.DataFrame:
    """Load daily aggregated sales for Demand Forecasting (LSTM / XGBoost)."""
    engine = get_engine()
    query = """
        SELECT
            DATE(transaction_date) AS sale_date,
            COUNT(transaction_id) AS num_transactions,
            SUM(total_amount) AS daily_revenue
        FROM transactions
        GROUP BY DATE(transaction_date)
        ORDER BY sale_date ASC
    """
    return pd.read_sql(query, engine)
