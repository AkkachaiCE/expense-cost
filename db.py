import sqlite3
from pathlib import Path
from datetime import date

DB_PATH = Path(__file__).parent / "data" / "expenses.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ref       TEXT,
                amount    REAL NOT NULL,
                payee     TEXT,
                date      TEXT NOT NULL,
                raw_qr    TEXT,
                raw_hash  TEXT UNIQUE NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)


def insert(ref: str | None, amount: float, payee: str, txn_date: str, raw_qr: str, raw_hash: str) -> bool:
    """Returns True if inserted, False if duplicate (same QR content)."""
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO transactions (ref, amount, payee, date, raw_qr, raw_hash) VALUES (?,?,?,?,?,?)",
                (ref, amount, payee, txn_date, raw_qr, raw_hash),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_month(year: int, month: int) -> list[sqlite3.Row]:
    prefix = f"{year}-{month:02d}"
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM transactions WHERE date LIKE ? ORDER BY date",
            (f"{prefix}%",),
        ).fetchall()


def get_recent(limit: int = 10) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM transactions ORDER BY date DESC LIMIT ?", (limit,)
        ).fetchall()


def delete_by_id(txn_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
        return cur.rowcount > 0
