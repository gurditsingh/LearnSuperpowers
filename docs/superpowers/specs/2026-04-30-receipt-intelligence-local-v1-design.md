# Receipt Intelligence Local V1 Design

Date: 2026-04-30
Scope: Single-user, local-only Streamlit app for receipt/PDF ingestion, extraction, categorization, and analytics dashboard.

## 1. Product Goal

A single user can upload receipt images or PDF bills, extract structured purchase data locally, categorize line items, and view month-wise spending breakdowns.

The system must extract:
- Vendor
- Purchase date
- Total and related monetary fields
- Line items and item amounts
- Category and subcategory per line item

The dashboard must show spending by:
- Month
- Category
- Subcategory
- Vendor
- Item

## 2. Confirmed V1 Decisions

- Release target: End-to-end v1 (ingestion + extraction + categorization + dashboard)
- User model: Single personal user
- Runtime: Local-only
- AI/OCR dependency: Fully offline (no cloud/API calls)
- Accuracy/speed target: Balanced default
- Dashboard: Read-only analytics views with filters
- Low-confidence handling: Mark as needs review; exclude from totals
- Interface: Local web app
- Stack: Streamlit + Python + SQLite
- Input coverage: Image receipts + text-based PDFs
- Taxonomy: Seeded defaults + user can add/rename locally
- Additional feature: Manual one-time multi-line entry flow with date/time auto-populated

## 3. Architecture

Use a single local Streamlit app with modular Python services.

### 3.1 Modules

- `ui`:
  - Upload screen
  - Manual entry form
  - Processing status
  - Needs-review list
  - Read-only analytics dashboard
- `ingestion`:
  - File validation for supported types
  - Local file persistence
  - Creation of initial receipt record
- `extraction`:
  - Text PDF extraction via `pdfplumber`
  - Image OCR via local OCR engine (final choice in implementation)
- `parsing`:
  - Convert OCR/text content into structured receipt fields
- `schemas` (Pydantic boundary):
  - Validate/coerce parsed and manual data before persistence
- `categorization`:
  - AI-assisted category/subcategory suggestion per line item
  - Rule-based boosts from vendor/item text and seeded taxonomy
- `confidence`:
  - Compute field/item/overall confidence for extracted receipts
- `storage`:
  - SQLite repository for normalized inserts and reads
- `analytics`:
  - Query and aggregate month/category/subcategory/vendor/item spending

### 3.2 Boundary Rule

Only Pydantic-validated objects are allowed to cross into the persistence layer. Invalid payloads are not written as processed data.

## 4. Data Model

All persisted locally in SQLite.

### 4.1 Tables

- `receipts`
  - `id`
  - `source_type` (`upload`, `manual`)
  - `source_file_path` (nullable for manual)
  - `file_type` (nullable for manual)
  - `uploaded_at`
  - `vendor_name`
  - `purchase_date`
  - `purchase_time` (manual default now; editable)
  - `currency`
  - `subtotal`
  - `tax`
  - `total`
  - `overall_confidence` (nullable for manual or informational)
  - `status` (`processed`, `needs_review`, `failed`)
  - `error_summary` (nullable)
  - `note` (nullable; mainly manual path)

- `receipt_items`
  - `id`
  - `receipt_id` (FK)
  - `raw_text`
  - `normalized_name`
  - `quantity` (nullable)
  - `unit_price` (nullable)
  - `line_total`
  - `category_id` (FK)
  - `subcategory_id` (FK)
  - `item_confidence` (nullable/manual informational)
  - `category_confidence`

- `vendors`
  - `id`
  - `canonical_name`
  - `aliases_json` (optional)

- `categories`
  - `id`
  - `name`
  - `is_seeded`

- `subcategories`
  - `id`
  - `category_id` (FK)
  - `name`
  - `is_seeded`

- `processing_events`
  - `id`
  - `receipt_id` (FK)
  - `stage` (`extract`, `parse`, `validate`, `categorize`, `persist`)
  - `result` (`ok`, `warning`, `error`)
  - `details`
  - `created_at`

## 5. Pydantic Schemas

Pydantic models enforce validation, typing, and coercion before SQLite writes.

- `ReceiptRawExtract`
  - Raw OCR/text blocks + source metadata
- `LineItemModel`
  - Normalized line item fields (name, quantity, prices, totals)
- `ReceiptNormalized`
  - Canonical receipt-level fields + list of `LineItemModel`
- `CategoryAssignmentModel`
  - Category/subcategory/confidence per item
- `ManualEntryModel`
  - Header (`vendor`, `date`, `time`, note) + multi-line items
- `PersistenceModel` (optional)
  - Final DB-ready normalized object used by repository layer

Validation/coercion requirements:
- Date/time parsing and normalization
- Decimal coercion for money fields
- Required-field checks for persisted processed records
- Enum checks for statuses and source types

## 6. Processing Flows

### 6.1 Upload Flow (receipt/image/PDF)

1. User uploads file in Streamlit.
2. Ingestion validates type and stores original file locally.
3. Stub `receipts` row created.
4. Extraction obtains text via PDF parser or OCR.
5. Parsing produces tentative structured fields.
6. Pydantic validation/coercion runs.
7. Categorization suggests category/subcategory per line item.
8. Confidence scoring computes item/overall confidence.
9. Decision:
   - If validation failure or low-confidence threshold breach: set `needs_review`.
   - If extraction/parsing unrecoverable error: set `failed`.
   - Else: set `processed` and persist normalized data.

### 6.2 Manual Entry Flow

1. User opens manual form.
2. Header defaults:
   - `date = today` (editable)
   - `time = now` (editable)
3. User adds multiple line items.
4. System auto-calculates grand total from line items.
5. On submit, Pydantic validates/coerces payload.
6. AI-assisted category/subcategory is suggested per line item.
7. User can adjust suggested categories before final save.
8. Record persists with `source_type=manual`, `status=processed`.
9. Manual entries are included immediately in dashboard totals.

No recurrence support in v1.

## 7. Dashboard Semantics

Read-only analytics.

### 7.1 Default Behavior

- Default view: current month spending by category
- Filters: month range, category, subcategory, vendor
- Drilldown path: category -> subcategory -> vendor -> item

### 7.2 Inclusion Rules

- Include only `status=processed` in spending totals
- Exclude `needs_review` and `failed` from totals
- Show count summary for `processed`, `needs_review`, `failed` for transparency

Manual entries (`source_type=manual`) are treated as processed and included once saved.

## 8. Error Handling

- Unsupported file type -> reject upload and log event
- OCR/parser failure -> `failed` with error summary
- Validation failure -> `needs_review` with reason metadata
- Low-confidence extraction/categorization -> `needs_review`

The app must preserve original upload path references to allow later inspection.

## 9. Testing Strategy

### 9.1 Unit Tests

- Parser normalization (dates, decimals, totals)
- Pydantic schema validation and coercion
- Categorization logic and confidence threshold behavior
- Manual-entry total auto-calculation and date/time defaults

### 9.2 Integration Tests

- Image upload -> processed/needs_review/failed status transitions
- Text PDF upload -> normalized persistence path
- Manual multi-line entry -> processed persistence and dashboard inclusion
- Monthly/category/subcategory aggregate accuracy

### 9.3 Fixtures

Curated local fixtures:
- Clean receipt image
- Noisy/low-quality receipt image
- Text PDF bill
- Edge-case number/date formats
- Manual entries with boundary values

Regression rule:
- Any extraction/categorization bug must add a fixture and regression test.

## 10. Non-Goals for V1

- Multi-user accounts or auth
- Cloud OCR/model APIs
- Scanned/image-only PDF support beyond current text-PDF scope
- Recurring manual expenses
- Dashboard edit workflows
- Advanced exports/imports

## 11. Open Implementation Decision

Select the primary local OCR engine at implementation time (for example `Tesseract` vs `PaddleOCR`) based on local setup complexity and balanced speed/accuracy testing.

## 12. Success Criteria

V1 is successful if:
- User can upload supported files and obtain structured local records
- User can manually add one-time multi-line expenses with date/time auto-filled and editable
- Line items are categorized with editable AI suggestions
- Dashboard accurately shows month/category/subcategory/vendor/item spending from processed records
- Needs-review/failed items are visible and excluded from totals
