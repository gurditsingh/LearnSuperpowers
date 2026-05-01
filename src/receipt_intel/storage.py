from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from receipt_intel.schemas import ReceiptNormalized


ALLOWED_SOURCE_TYPES = {"upload", "manual"}
ALLOWED_STATUSES = {"processed", "needs_review", "failed"}

SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    create table if not exists categories (
        id integer primary key autoincrement,
        name text not null unique,
        is_seeded integer not null default 0
    )
    """,
    """
    create table if not exists subcategories (
        id integer primary key autoincrement,
        category_id integer not null references categories(id) on delete cascade,
        name text not null,
        is_seeded integer not null default 0,
        unique(category_id, name)
    )
    """,
    """
    create table if not exists receipts (
        id integer primary key autoincrement,
        source_type text not null,
        source_file_path text,
        file_type text,
        uploaded_at text not null,
        vendor_name text not null,
        purchase_date text,
        purchase_time text,
        currency text not null,
        subtotal text,
        tax text,
        total text not null,
        overall_confidence real,
        status text not null,
        error_summary text,
        note text
    )
    """,
    """
    create table if not exists receipt_items (
        id integer primary key autoincrement,
        receipt_id integer not null references receipts(id) on delete cascade,
        raw_text text,
        normalized_name text not null,
        quantity text,
        unit_price text,
        line_total text not null,
        category_id integer,
        subcategory_id integer,
        item_confidence real,
        category_confidence real
    )
    """,
)


def get_conn(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    return conn


def init_db(db_path: str | Path) -> None:
    with get_conn(db_path) as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
        conn.commit()


def _decimal_to_text(value: object | None) -> str | None:
    return None if value is None else str(value)


def _validate_source_type(source_type: str) -> str:
    if source_type not in ALLOWED_SOURCE_TYPES:
        raise ValueError(f"invalid source_type: {source_type}")
    return source_type


def _validate_status(status: str) -> str:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"invalid status: {status}")
    return status


def _get_or_create_category_id(conn: sqlite3.Connection, category: str) -> int:
    row = conn.execute(
        "select id from categories where name = ?",
        (category,),
    ).fetchone()
    if row:
        return int(row["id"])

    cursor = conn.execute(
        "insert into categories (name, is_seeded) values (?, 0)",
        (category,),
    )
    return int(cursor.lastrowid)


def _get_or_create_subcategory_id(
    conn: sqlite3.Connection,
    category_id: int,
    subcategory: str,
) -> int:
    row = conn.execute(
        "select id from subcategories where category_id = ? and name = ?",
        (category_id, subcategory),
    ).fetchone()
    if row:
        return int(row["id"])

    cursor = conn.execute(
        "insert into subcategories (category_id, name, is_seeded) values (?, ?, 0)",
        (category_id, subcategory),
    )
    return int(cursor.lastrowid)


def save_receipt(
    db_path: str | Path,
    receipt: ReceiptNormalized,
    source_type: str,
    status: str = "processed",
    error_summary: str | None = None,
    note: str | None = None,
    source_file_path: str | None = None,
    file_type: str | None = None,
    item_categories: list[tuple[str, str, float | None]] | None = None,
) -> int:
    init_db(db_path)
    source_type = _validate_source_type(source_type)
    status = _validate_status(status)

    with get_conn(db_path) as conn:
        cursor = conn.execute(
            """
            insert into receipts (
                source_type,
                source_file_path,
                file_type,
                uploaded_at,
                vendor_name,
                purchase_date,
                purchase_time,
                currency,
                subtotal,
                tax,
                total,
                overall_confidence,
                status,
                error_summary,
                note
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_type,
                source_file_path,
                file_type,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                receipt.vendor_name,
                receipt.purchase_date.isoformat() if receipt.purchase_date else None,
                receipt.purchase_time.isoformat(timespec="seconds") if receipt.purchase_time else None,
                receipt.currency,
                _decimal_to_text(receipt.subtotal),
                _decimal_to_text(receipt.tax),
                _decimal_to_text(receipt.total),
                None,
                status,
                error_summary,
                note,
            ),
        )
        receipt_id = cursor.lastrowid

        rows: list[tuple[object, ...]] = []
        for index, item in enumerate(receipt.line_items):
            category_id: int | None = None
            subcategory_id: int | None = None
            category_confidence: float | None = None
            if item_categories and index < len(item_categories):
                category_name, subcategory_name, confidence = item_categories[index]
                category_id = _get_or_create_category_id(conn, category_name)
                subcategory_id = _get_or_create_subcategory_id(
                    conn,
                    category_id,
                    subcategory_name,
                )
                category_confidence = confidence

            rows.append(
                (
                    receipt_id,
                    item.raw_text,
                    item.normalized_name,
                    _decimal_to_text(item.quantity),
                    _decimal_to_text(item.unit_price),
                    _decimal_to_text(item.line_total),
                    category_id,
                    subcategory_id,
                    None,
                    category_confidence,
                )
            )

        conn.executemany(
            """
            insert into receipt_items (
                receipt_id,
                raw_text,
                normalized_name,
                quantity,
                unit_price,
                line_total,
                category_id,
                subcategory_id,
                item_confidence,
                category_confidence
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()

    return int(receipt_id)


def save_processed_receipt(
    db_path: str | Path,
    receipt: ReceiptNormalized,
    source_type: str,
    source_file_path: str | None = None,
    file_type: str | None = None,
    item_categories: list[tuple[str, str, float | None]] | None = None,
) -> int:
    return save_receipt(
        db_path,
        receipt,
        source_type=source_type,
        status="processed",
        source_file_path=source_file_path,
        file_type=file_type,
        item_categories=item_categories,
    )
