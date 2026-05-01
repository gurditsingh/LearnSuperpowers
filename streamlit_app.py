from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from receipt_intel.analytics import monthly_category_totals
from receipt_intel.pipeline import process_manual_entry, process_uploaded_text

try:
    import streamlit as st
except ImportError:  # pragma: no cover - exercised only when launching the app
    st = None


APP_TITLE = "Receipt Intelligence"
DEFAULT_DB_PATH = Path("receipt_intel.db")


def _require_streamlit() -> None:
    if st is None:
        raise RuntimeError("streamlit is required to run the UI")


def _parse_manual_items(raw_text: str) -> list[dict]:
    items: list[dict] = []
    for line_number, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        parts = line.rsplit(",", 1)
        if len(parts) != 2:
            raise ValueError(f"line {line_number} must use 'name, amount' format")

        name, amount_text = (part.strip() for part in parts)
        if not name:
            raise ValueError(f"line {line_number} is missing an item name")

        try:
            amount = Decimal(amount_text)
        except InvalidOperation as exc:
            raise ValueError(f"line {line_number} has an invalid amount") from exc

        items.append({"normalized_name": name, "line_total": amount})

    if not items:
        raise ValueError("add at least one line item")

    return items


def _load_uploaded_text(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    return uploaded_file.getvalue().decode("utf-8", errors="ignore")


def _render_upload_mode(db_path: Path) -> None:
    st.subheader("Upload Receipt")
    uploaded_file = st.file_uploader(
        "Upload a text receipt or PDF text export",
        type=["txt", "pdf", "md"],
    )
    pasted_text = st.text_area("Or paste receipt text", height=220)

    if st.button("Process upload", type="primary"):
        text = pasted_text.strip() or _load_uploaded_text(uploaded_file).strip()
        if not text:
            st.error("Provide receipt text by upload or paste.")
            return

        result = process_uploaded_text(db_path, text)
        st.write({"status": result.status, "receipt_id": result.receipt_id})
        if result.status == "processed":
            st.success("Receipt processed.")
        else:
            st.warning("Receipt needs review.")


def _render_manual_mode(db_path: Path) -> None:
    st.subheader("Manual Entry")
    vendor = st.text_input("Vendor")
    purchase_date = st.date_input("Purchase date", value=date.today())
    item_text = st.text_area(
        "Line items, one per line in `name, amount` format",
        height=220,
        placeholder="Rent, 1200.00\nParking, 50.00",
    )
    note = st.text_input("Note", value="")

    if st.button("Save manual entry", type="primary"):
        try:
            if not vendor.strip():
                raise ValueError("vendor is required")
            line_items = _parse_manual_items(item_text)
            payload = {
                "vendor": vendor.strip(),
                "purchase_date": purchase_date,
                "note": note.strip() or None,
                "line_items": line_items,
            }
            result = process_manual_entry(db_path, payload)
        except (ValueError, KeyError) as exc:
            st.error(str(exc))
            return

        st.success(f"Saved manual receipt {result.receipt_id} for total {result.total}.")


def _render_dashboard_mode(db_path: Path) -> None:
    st.subheader("Dashboard")
    month = st.date_input("Month", value=date.today().replace(day=1))
    rows = monthly_category_totals(db_path, month=month.strftime("%Y-%m"))
    total = sum((row["total"] for row in rows), 0.0)

    st.metric("Monthly total", f"{total:.2f}")
    if rows:
        st.table(rows)
        st.bar_chart({row["category"]: row["total"] for row in rows})
    else:
        st.info("No processed receipts for this month.")


def main() -> None:
    _require_streamlit()
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    st.title(APP_TITLE)
    st.caption("Local-only upload, manual entry, and monthly dashboard.")

    db_path = Path(st.session_state.get("db_path", DEFAULT_DB_PATH))
    st.session_state["db_path"] = str(db_path)

    mode = st.selectbox(
        "Mode",
        ["Upload Receipt", "Manual Entry", "Dashboard"],
        index=0,
    )

    if mode == "Upload Receipt":
        _render_upload_mode(db_path)
    elif mode == "Manual Entry":
        _render_manual_mode(db_path)
    else:
        _render_dashboard_mode(db_path)


if __name__ == "__main__":
    main()
