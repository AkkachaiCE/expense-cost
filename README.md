# Expense Cost Tracker

A mobile-friendly web app for tracking Thai bank transfer expenses by scanning PromptPay slip images.

## How it works

1. Take a photo of a Thai bank slip (SCB, KBank, etc.)
2. Upload it via the web UI — accessible from your iPhone on the same network
3. The app decodes the QR code on the slip, OCRs the amount and payee, and stores it in a local SQLite database
4. View a monthly spending report with a day-by-day breakdown

Duplicate uploads are detected by hashing the raw QR content, so re-uploading the same slip is safe.

## Stack

- **FastAPI** + **Uvicorn** — web server
- **zxing-cpp** — QR code decoding
- **Tesseract** (`tha+eng`) — OCR for amount and payee extraction
- **SQLite** — local storage via `data/expenses.db`
- **Jinja2** — server-side HTML templates

## Setup

Requires Python 3.12+ and [uv](https://github.com/astral-sh/uv). Also requires Tesseract with Thai language data installed.

```bash
# macOS
brew install tesseract tesseract-lang

# Install Python deps
uv sync
```

## Running

```bash
uv run python main.py
```

The terminal will print the local network URL (e.g. `http://your-mac.local:8000`) — open that on your iPhone while both devices are on the same Wi-Fi.

## Routes

| Route | Description |
|---|---|
| `GET /` | Upload page |
| `POST /upload` | Accept one or more slip images |
| `GET /report?month=YYYY-MM` | Monthly spending report |
| `DELETE /transaction/{id}` | Remove a transaction |

## Data

All data is stored locally under `data/` (excluded from git):
- `data/expenses.db` — SQLite database
- `data/images/` — uploaded slip images
