# Receipt Intelligence

Local-only receipt parsing, manual entry, and monthly totals for the `receipt_intel` app.

## Setup

Install the project with dev dependencies:

```bash
python -m pip install -e '.[dev]'
```

## Test

Run the parsing regression test:

```bash
pytest tests/unit/test_parsing.py -v
```

Run the full verification suite:

```bash
pytest -v
```

## Run

Start the Streamlit app in headless mode:

```bash
streamlit run streamlit_app.py --server.headless true
```

Start the app with the browser UI:

```bash
streamlit run streamlit_app.py
```
