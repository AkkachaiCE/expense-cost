from datetime import date
from collections import defaultdict

import db


def monthly_summary(year: int, month: int) -> dict:
    rows = db.get_month(year, month)
    total = sum(r["amount"] for r in rows)
    by_day: dict[str, float] = defaultdict(float)
    for r in rows:
        by_day[r["date"]] += r["amount"]

    return {
        "year": year,
        "month": month,
        "total": total,
        "count": len(rows),
        "by_day": dict(sorted(by_day.items())),
        "transactions": [dict(r) for r in rows],
    }


def current_month_summary() -> dict:
    today = date.today()
    return monthly_summary(today.year, today.month)
