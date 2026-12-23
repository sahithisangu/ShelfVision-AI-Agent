"""SQLite-backed repository functions for ShelfVision.

The database is local for the hackathon MVP. Set SHELFVISION_DB_PATH to
choose another location. Do not commit the generated .db file.
"""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DB_PATH = Path(os.getenv("SHELFVISION_DB_PATH", "data/shelfvision.db"))

INITIAL_INVENTORY = [
    {"product": "Atta", "stock_units": 18, "daily_demand_units": 3.0, "unit": "packs", "confidence": "medium"},
    {"product": "Rice", "stock_units": 25, "daily_demand_units": 5.0, "unit": "packs", "confidence": "medium"},
    {"product": "Oil", "stock_units": 12, "daily_demand_units": 3.0, "unit": "bottles", "confidence": "medium"},
    {"product": "Sugar", "stock_units": 6, "daily_demand_units": 3.0, "unit": "packs", "confidence": "low"},
]

# These are deliberately labelled demo values, not real distributor offers.
DISTRIBUTORS = [
    {"name": "Metro Wholesale (simulated)", "price_factor": 1.00, "delivery_days": 1, "scheme": "No scheme"},
    {"name": "City Distributors (simulated)", "price_factor": 0.97, "delivery_days": 2, "scheme": "3% sample discount"},
    {"name": "Local Supply Hub (simulated)", "price_factor": 1.03, "delivery_days": 1, "scheme": "Fast delivery"},
]


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    connection = _connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def initialize_database() -> None:
    """Create tables and seed sample inventory only when the table is empty."""
    with _connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                product TEXT PRIMARY KEY COLLATE NOCASE,
                stock_units INTEGER NOT NULL CHECK (stock_units >= 0),
                daily_demand_units REAL NOT NULL CHECK (daily_demand_units >= 0),
                unit TEXT NOT NULL,
                confidence TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        count = connection.execute("SELECT COUNT(*) FROM inventory").fetchone()[0]
        if count == 0:
            connection.executemany(
                """
                INSERT INTO inventory
                    (product, stock_units, daily_demand_units, unit, confidence, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (item["product"], item["stock_units"], item["daily_demand_units"],
                     item["unit"], item["confidence"], _now())
                    for item in INITIAL_INVENTORY
                ],
            )


def get_inventory() -> list[dict[str, Any]]:
    with _connection() as connection:
        rows = connection.execute(
            "SELECT product, stock_units, daily_demand_units, unit, confidence, updated_at "
            "FROM inventory ORDER BY product"
        ).fetchall()
    return [dict(row) for row in rows]


def get_product(product: str) -> dict[str, Any] | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT product, stock_units, daily_demand_units, unit, confidence, updated_at "
            "FROM inventory WHERE product = ?",
            (product.strip(),),
        ).fetchone()
    return dict(row) if row else None


def add_product(product: str, stock_units: int, daily_demand_units: float, unit: str) -> dict[str, Any] | None:
    try:
        with _connection() as connection:
            connection.execute(
                """
                INSERT INTO inventory
                    (product, stock_units, daily_demand_units, unit, confidence, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (product.strip(), stock_units, daily_demand_units, unit.strip(), "owner-entered", _now()),
            )
    except sqlite3.IntegrityError:
        return None
    return get_product(product)


def update_product(product: str, changes: dict[str, Any]) -> dict[str, Any] | None:
    allowed = {"stock_units", "daily_demand_units", "unit", "confidence"}
    updates = {key: value for key, value in changes.items() if key in allowed}
    if not updates:
        return get_product(product)

    assignments = ", ".join(f"{column} = ?" for column in updates)
    values = list(updates.values()) + [_now(), product.strip()]
    with _connection() as connection:
        cursor = connection.execute(
            f"UPDATE inventory SET {assignments}, updated_at = ? WHERE product = ?",
            values,
        )
        if cursor.rowcount == 0:
            return None
    return get_product(product)


def update_stock(product: str, stock_units: int) -> dict[str, Any] | None:
    return update_product(product, {"stock_units": stock_units})


def delete_product(product: str) -> bool:
    with _connection() as connection:
        cursor = connection.execute("DELETE FROM inventory WHERE product = ?", (product.strip(),))
        return cursor.rowcount > 0


def save_order(order: dict[str, Any]) -> dict[str, Any]:
    now = _now()
    payload = dict(order)
    with _connection() as connection:
        connection.execute(
            """
            INSERT INTO orders (order_id, status, payload_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["order_id"], payload["status"], json.dumps(payload), now, now),
        )
    return payload


def get_order(order_id: str) -> dict[str, Any] | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT payload_json FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
    return json.loads(row["payload_json"]) if row else None


def list_orders() -> list[dict[str, Any]]:
    with _connection() as connection:
        rows = connection.execute(
            "SELECT payload_json FROM orders ORDER BY created_at DESC"
        ).fetchall()
    return [json.loads(row["payload_json"]) for row in rows]


def approve_order(order_id: str) -> dict[str, Any] | None:
    order = get_order(order_id)
    if not order:
        return None
    if order["status"] == "approved_in_demo":
        return order
    order["status"] = "approved_in_demo"
    now = _now()
    with _connection() as connection:
        connection.execute(
            "UPDATE orders SET status = ?, payload_json = ?, updated_at = ? WHERE order_id = ?",
            (order["status"], json.dumps(order), now, order_id),
        )
    return order
