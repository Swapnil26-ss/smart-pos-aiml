import os
from datetime import datetime, timedelta, timezone
from typing import List

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))
router = APIRouter()


class BillItem(BaseModel):
    product_id: int
    quantity: int


class BillRequest(BaseModel):
    customer_id: int = 1
    payment_method: str = "UPI"
    items: List[BillItem]


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/billing/create")
def create_bill(bill: BillRequest):
    if not bill.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    low_stock_alerts = []
    with engine.begin() as conn:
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


@router.post("/auth/login")
def login(req: LoginRequest):
    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT user_id, username, password_hash, role FROM users WHERE username = :u"),
            {"u": req.username},
        ).fetchone()

    if not user or not bcrypt.checkpw(req.password.encode("utf-8"), user.password_hash.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    secret = os.getenv("JWT_SECRET_KEY", "smart_pos_secret")
    payload = {
        "sub": user.username,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "role": user.role}