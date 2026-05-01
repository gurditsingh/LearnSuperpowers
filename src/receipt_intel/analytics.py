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


def monthly_subcategory_totals(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)
    month_key = _normalize_month(month)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                coalesce(sc.name, 'Uncategorized') as subcategory,
                sum(cast(ri.line_total as real)) as total
            from receipts r
            join receipt_items ri on ri.receipt_id = r.id
            left join subcategories sc on sc.id = ri.subcategory_id
            where r.status = 'processed'
              and substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            group by subcategory
            order by total desc, subcategory asc
            """,
            (month_key,),
        ).fetchall()
    return [{"subcategory": row["subcategory"], "total": float(row["total"])} for row in rows]


def monthly_vendor_totals(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)
    month_key = _normalize_month(month)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                r.vendor_name as vendor,
                sum(cast(ri.line_total as real)) as total
            from receipts r
            join receipt_items ri on ri.receipt_id = r.id
            where r.status = 'processed'
              and substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            group by vendor
            order by total desc, vendor asc
            """,
            (month_key,),
        ).fetchall()
    return [{"vendor": row["vendor"], "total": float(row["total"])} for row in rows]


def monthly_item_totals(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)
    month_key = _normalize_month(month)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                coalesce(ri.normalized_name, ri.raw_text, 'Unknown') as item,
                sum(cast(ri.line_total as real)) as total
            from receipts r
            join receipt_items ri on ri.receipt_id = r.id
            where r.status = 'processed'
              and substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            group by item
            order by total desc, item asc
            """,
            (month_key,),
        ).fetchall()
    return [{"item": row["item"], "total": float(row["total"])} for row in rows]


def monthly_status_counts(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)
    month_key = _normalize_month(month)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                r.status as status,
                count(*) as count
            from receipts r
            where substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            group by status
            order by status
            """,
            (month_key,),
        ).fetchall()
    return [{"status": row["status"], "count": int(row["count"])} for row in rows]
