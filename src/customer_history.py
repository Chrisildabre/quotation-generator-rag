import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path("data/customer_history.db")

def _get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_email TEXT NOT NULL,
            email_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    return conn

def is_repeat_customer(customer_email: str) -> bool:
    if not customer_email:
        return False
    conn = _get_connection()
    cursor = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE customer_email = ?", (customer_email,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def get_past_orders(customer_email: str, limit: int = 3) -> list[str]:
    conn = _get_connection()
    cursor = conn.execute(
        "SELECT email_text, created_at FROM orders WHERE customer_email = ? ORDER BY created_at DESC LIMIT ?",
        (customer_email, limit),
    )
    rows = cursor.fetchall()
    conn.close()
    return [f"{created_at}: {text[:100]}" for text, created_at in rows]

def record_order(customer_email: str, email_text: str):
    if not customer_email:
        return
    conn = _get_connection()
    conn.execute(
        "INSERT INTO orders (customer_email, email_text, created_at) VALUES (?, ?, ?)",
        (customer_email, email_text, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()