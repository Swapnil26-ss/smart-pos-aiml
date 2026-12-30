import os
import random
from datetime import datetime, timedelta
import bcrypt
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file! Please create .env from .env.example.")

engine = create_engine(DATABASE_URL)

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def seed_database():
    with engine.begin() as conn:
        print("1. Seeding Users (Manager & Cashier)...")
        users = [
            ("manager1", hash_password("manager123"), "Manager"),
            ("cashier1", hash_password("cashier123"), "Cashier"),
        ]
        for username, pw_hash, role in users:
            conn.execute(
                text("""
                    INSERT INTO users (username, password_hash, role)
                    VALUES (:u, :p, :r)
                    ON CONFLICT (username) DO NOTHING
                """),
                {"u": username, "p": pw_hash, "r": role},
            )

        print("2. Seeding Products...")
        products = [
            ("Amul Milk 1L", "Dairy", 66.00, 120, 20),
            ("Amul Butter 100g", "Dairy", 56.00, 80, 15),
            ("Brown Bread", "Bakery", 45.00, 90, 15),
            ("White Bread", "Bakery", 40.00, 100, 20),
            ("Lays Classic Chips", "Snacks", 20.00, 200, 30),
            ("Kurkure Masala", "Snacks", 20.00, 180, 30),
            ("Coca Cola 750ml", "Beverages", 45.00, 150, 25),
            ("Sprite 750ml", "Beverages", 45.00, 140, 25),
            ("Tata Tea Gold 250g", "Groceries", 145.00, 75, 15),
            ("Nescafe Classic 50g", "Beverages", 165.00, 60, 10),
            ("Sugar 1kg", "Groceries", 48.00, 110, 20),
            ("Basmati Rice 5kg", "Groceries", 450.00, 50, 10),
            ("Fortune Sunflower Oil 1L", "Groceries", 140.00, 85, 15),
            ("Maggi Noodles Pack", "Snacks", 14.00, 250, 40),
            ("Tomato Ketchup 500g", "Groceries", 95.00, 70, 12),
            ("Dove Soap", "Personal Care", 65.00, 95, 15),
            ("Colgate Toothpaste 150g", "Personal Care", 92.00, 85, 15),
            ("Head & Shoulders 180ml", "Personal Care", 195.00, 55, 10),
            ("Dairy Milk Silk", "Snacks", 80.00, 110, 20),
            ("Paneer 200g", "Dairy", 90.00, 45, 10),
        ]
        existing_prods = conn.execute(text("SELECT COUNT(*) FROM products")).scalar()
        if existing_prods == 0:
            for name, cat, price, stock, reorder in products:
                conn.execute(
                    text("""
                        INSERT INTO products (name, category, price, stock_qty, reorder_level)
                        VALUES (:n, :c, :p, :s, :r)
                    """),
                    {"n": name, "c": cat, "p": price, "s": stock, "r": reorder},
                )

        print("3. Seeding Customers...")
        existing_custs = conn.execute(text("SELECT COUNT(*) FROM customers")).scalar()
        if existing_custs == 0:
            for i in range(1, 251):
                conn.execute(
                    text("""
                        INSERT INTO customers (name, phone)
                        VALUES (:n, :ph)
                        ON CONFLICT (phone) DO NOTHING
                    """),
                    {"n": f"Customer_{i}", "ph": f"98765{i:05d}"},
                )

        # Fetch IDs
        product_rows = conn.execute(text("SELECT product_id, name, price FROM products")).fetchall()
        customer_ids = [r[0] for r in conn.execute(text("SELECT customer_id FROM customers")).fetchall()]
        cashier_id = conn.execute(text("SELECT user_id FROM users WHERE role='Cashier' LIMIT 1")).scalar()

        existing_tx = conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar()
        if existing_tx > 0:
            print(f"Transactions already seeded ({existing_tx} rows). Skipping.")
            return

        print("4. Seeding 3,000+ Realistic Transactions (Direct into PostgreSQL)...")
        prod_map = {r[1]: (r[0], float(r[2])) for r in product_rows}
        combos = [
            ["Amul Milk 1L", "Brown Bread", "Amul Butter 100g"],
            ["Lays Classic Chips", "Coca Cola 750ml", "Kurkure Masala"],
            ["Tata Tea Gold 250g", "Sugar 1kg", "Amul Milk 1L"],
            ["Maggi Noodles Pack", "Tomato Ketchup 500g"],
            ["Dove Soap", "Colgate Toothpaste 150g", "Head & Shoulders 180ml"],
        ]

        start_date = datetime.now() - timedelta(days=365)
        for i in range(3000):
            days_offset = random.randint(0, 365)
            tx_date = start_date + timedelta(days=days_offset, hours=random.randint(9, 21), minutes=random.randint(0, 59))
            cust_id = random.choice(customer_ids)
            payment = random.choice(["UPI", "Cash", "Card"])

            # Pick a combo or random products
            if random.random() < 0.65:
                chosen_names = random.choice(combos)
            else:
                chosen_names = random.sample(list(prod_map.keys()), k=random.randint(1, 4))

            items = []
            subtotal = 0.0
            for pname in chosen_names:
                pid, price = prod_map[pname]
                qty = random.randint(1, 3)
                # Inject ~2% anomalous high-quantity transactions for Isolation Forest
                if random.random() < 0.02:
                    qty = random.randint(15, 30)
                subtotal += price * qty
                items.append((pid, qty, price))

            discount = round(subtotal * 0.05, 2) if subtotal > 300 else 0.0
            tax = round((subtotal - discount) * 0.05, 2)
            total = round(subtotal - discount + tax, 2)

            tx_id = conn.execute(
                text("""
                    INSERT INTO transactions (customer_id, cashier_id, total_amount, discount_amount, tax_amount, payment_method, transaction_date)
                    VALUES (:cid, :caid, :tot, :disc, :tax, :pm, :dt)
                    RETURNING transaction_id
                """),
                {"cid": cust_id, "caid": cashier_id, "tot": total, "disc": discount, "tax": tax, "pm": payment, "dt": tx_date},
            ).scalar()

            for pid, qty, price in items:
                conn.execute(
                    text("""
                        INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price)
                        VALUES (:tid, :pid, :q, :up)
                    """),
                    {"tid": tx_id, "pid": pid, "q": qty, "up": price},
                )

            if (i + 1) % 500 == 0:
                print(f"   Inserted {i + 1} / 3000 transactions...")

        print("Database seeding completed successfully!")

if __name__ == "__main__":
    seed_database()
