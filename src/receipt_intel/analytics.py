from __future__ import annotations

from pathlib import Path

from receipt_intel.storage import get_conn, init_db


def monthly_category_totals(db_path: str | Path, month: str) -> list[dict]:
    init_db(db_path)

    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            select
                ri.category_id as category_id,
                printf('%.2f', sum(cast(ri.line_total as real))) as total
            from receipts as r
            join receipt_items as ri on ri.receipt_id = r.id
            where r.status = 'processed'
              and substr(coalesce(r.purchase_date, r.uploaded_at), 1, 7) = ?
            group by ri.category_id
            order by ri.category_id
            """,
            (month,),
        ).fetchall()

    return [dict(row) for row in rows]
