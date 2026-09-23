from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator


SEED_PRODUCTS = (
    ("oreo", "Oreo Original", 3500, "Cookies", "🍪"),
    ("lays", "Lay's Classic", 2000, "Snacks", "🥔"),
    ("colgate", "Colgate Strong Teeth", 6800, "Personal care", "🪥"),
    ("dettol", "Dettol Antiseptic", 9900, "Health", "🧴"),
    ("maggi", "Maggi 2-Minute Noodles", 1400, "Groceries", "🍜"),
)


@contextmanager
def connect(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize(db_path: Path | str) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price_paise INTEGER NOT NULL CHECK (price_paise >= 0),
                category TEXT NOT NULL,
                emoji TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cart_items (
                product_id TEXT PRIMARY KEY REFERENCES products(id),
                quantity INTEGER NOT NULL CHECK (quantity >= 0),
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS scan_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                action TEXT,
                product_id TEXT,
                confidence REAL,
                winning_frames INTEGER,
                total_frames INTEGER,
                source TEXT NOT NULL,
                accepted INTEGER NOT NULL,
                reason TEXT NOT NULL
            );
            """
        )
        connection.executemany(
            """
            INSERT OR IGNORE INTO products (id, name, price_paise, category, emoji)
            VALUES (?, ?, ?, ?, ?)
            """,
            SEED_PRODUCTS,
        )
