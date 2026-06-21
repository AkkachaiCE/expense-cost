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
                ref       TEXT UNIQUE,
                amount    REAL NOT NULL,
                payee     TEXT,
                date      TEXT NOT NULL,
                raw_qr    TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)


def insert(ref: str, amount: float, payee: str, txn_date: str, raw_qr: str) -> bool:
    """Returns True if inserted, False if duplicate ref."""
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO transactions (ref, amount, payee, date, raw_qr) VALUES (?,?,?,?,?)",
                (ref, amount, payee, txn_date, raw_qr),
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


def delete_by_ref(ref: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM transactions WHERE ref = ?", (ref,))
        return cur.rowcount > 0
