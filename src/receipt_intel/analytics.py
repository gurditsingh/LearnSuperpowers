from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from receipt_intel.categorization import categorize_item
from receipt_intel.storage import get_conn, init_db


def _normalize_month(month: str) -> str:
    return month[:7]


def monthly_category_totals(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)
    month_key = _normalize_month(month)

    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                r.vendor_name as vendor_name,
                coalesce(ri.normalized_name, ri.raw_text, '') as item_name,
                c.name as persisted_category,
                ri.line_total as line_total
            from receipts as r
            join receipt_items as ri on ri.receipt_id = r.id
            left join categories as c on c.id = ri.category_id
            where r.status = 'processed'
              and substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            order by r.id, ri.id
            """,
            (month_key,),
        ).fetchall()

    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for row in rows:
        category = row["persisted_category"]
        if not category:
            category = categorize_item(
                vendor=row["vendor_name"],
                item_name=row["item_name"],
            ).category
        totals[category] += Decimal(str(row["line_total"]))

    return [
        {"category": category, "total": float(total)}
        for category, total in sorted(totals.items())
    ]
