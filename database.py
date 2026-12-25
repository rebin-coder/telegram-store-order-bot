import sqlite3
import json
from datetime import datetime
from typing import Optional

DEFAULT_PRODUCTS = [
    (
        "Minimalist Hoodie",
        35.0,
        "Heavyweight cotton, dark charcoal fit.",
        "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=600",
    ),
    (
        "Wireless Earbuds",
        50.0,
        "Active noise cancellation, 24h battery life.",
        "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600",
    ),
    (
        "Mechanical Keyboard",
        85.0,
        "Compact 65% layout with tactile switches.",
        "https://images.unsplash.com/photo-1595225476474-87563907a212?w=600",
    ),
]

DEFAULT_PROMOS = [
    ("SAVE10", 10),
    ("WELCOME20", 20),
]


class Database:
    def __init__(self, db_path: str = "store.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price REAL NOT NULL,
                    description TEXT,
                    photo TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_code TEXT UNIQUE NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    customer_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    address TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    subtotal REAL NOT NULL,
                    discount REAL DEFAULT 0,
                    promo_code TEXT,
                    total REAL NOT NULL,
                    status TEXT DEFAULT 'Pending',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS promos (
                    code TEXT PRIMARY KEY,
                    percent INTEGER NOT NULL
                )
            """)

            # Seed default products if table is empty
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT INTO products (name, price, description, photo) VALUES (?, ?, ?, ?)",
                    DEFAULT_PRODUCTS,
                )

            # Seed default promo codes
            promo_count = conn.execute("SELECT COUNT(*) FROM promos").fetchone()[0]
            if promo_count == 0:
                conn.executemany(
                    "INSERT OR IGNORE INTO promos (code, percent) VALUES (?, ?)",
                    DEFAULT_PROMOS,
                )

    # ---------- Products ----------
    def get_products(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()

    def get_product(self, product_id: int) -> Optional[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()

    def add_product(self, name: str, price: float, description: str, photo: Optional[str] = None) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO products (name, price, description, photo) VALUES (?, ?, ?, ?)",
                (name, price, description, photo),
            )
            return cur.lastrowid

    def delete_product(self, product_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))

    # ---------- Promos ----------
    def get_promo_discount(self, code: str) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT percent FROM promos WHERE UPPER(code) = UPPER(?)", (code.strip(),)).fetchone()
            return int(row["percent"]) if row else 0

    # ---------- Orders ----------
    def create_order(
        self,
        user_id: int,
        username: str,
        customer_name: str,
        phone: str,
        address: str,
        items: list[dict],
        subtotal: float,
        discount: float,
        promo_code: Optional[str],
        total: float,
    ) -> str:
        order_code = f"ORD-{int(datetime.now().timestamp())}"
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_code, user_id, username, customer_name, phone, address,
                    items_json, subtotal, discount, promo_code, total, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
                """,
                (
                    order_code,
                    user_id,
                    username,
                    customer_name,
                    phone,
                    address,
                    json.dumps(items, ensure_ascii=False),
                    subtotal,
                    discount,
                    promo_code,
                    total,
                    created_at,
                ),
            )
        return order_code

    def get_user_orders(self, user_id: int) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                (user_id,),
            ).fetchall()

    def get_recent_orders(self, limit: int = 10) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    def get_order_by_code(self, order_code: str) -> Optional[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM orders WHERE order_code = ?", (order_code,)).fetchone()

    def update_order_status(self, order_code: str, status: str) -> Optional[sqlite3.Row]:
        with self._connect() as conn:
            conn.execute("UPDATE orders SET status = ? WHERE order_code = ?", (status, order_code))
            return conn.execute("SELECT * FROM orders WHERE order_code = ?", (order_code,)).fetchone()

    def get_stats(self) -> dict:
        with self._connect() as conn:
            total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            total_revenue = conn.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE status != 'Cancelled'").fetchone()[0]
            pending_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'Pending'").fetchone()[0]
            return {
                "total_orders": total_orders,
                "total_revenue": round(total_revenue, 2),
                "pending_orders": pending_orders,
            }
