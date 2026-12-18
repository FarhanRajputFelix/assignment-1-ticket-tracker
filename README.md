# Mini Task/Ticket Tracker

PSEB AI Bootcamp, Assignment 1 (Week 1, Day 2).
FastAPI + SQLite backend, Pydantic validation, Streamlit UI, pytest tests.

**Live app:** https://ticket-trackerx.streamlit.app/

## Project layout

```
app/        FastAPI app (main.py), SQLite layer (db.py), Pydantic models (schemas.py)
ui/         Streamlit UI (streamlit_app.py), HTTP client for the API (api_client.py),
            and embedded_api.py (runs the API in-process on Streamlit Cloud)
tests/      pytest suite (uses tmp_path, never touches tickets.db)
```

The UI never opens the database. It only calls the API over HTTP.

## Install

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
```

`.env`, `.venv/` and `*.db` are git-ignored.

## Run

Start the API (terminal 1):

```bash
uvicorn app.main:app --reload
```

Swagger docs: http://127.0.0.1:8000/docs

Start the UI (terminal 2):

```bash
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501. The UI reads `API_URL` from `.env` (default `http://127.0.0.1:8000`).

## Deploy on Streamlit Cloud (one app, API included)

1. Go to https://share.streamlit.io/ and create an app from this repo, branch `main`.
2. Main file path: `ui/streamlit_app.py`.
3. Deploy. No secrets are needed.

Streamlit Cloud runs a single process, so when no API is reachable on `127.0.0.1` the UI starts the
FastAPI app itself in a background thread (`ui/embedded_api.py`) and still talks to it over HTTP.
Note: tickets are stored in a SQLite file on the container, so they reset when the app restarts.

## Run tests

```bash
pytest -v
```

## API

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health` | `{"status": "ok"}` |
| POST | `/tickets` | create, returns 201 |
| GET | `/tickets?priority=&status=` | list, filtered in SQL |
| PATCH | `/tickets/{id}` | update `status` and/or `priority`, 404 if missing |
| DELETE | `/tickets/{id}` | returns 204, 404 if missing |

Validation: empty/blank title, invalid priority or invalid status return 422.
Allowed values: priority `low|medium|high`, status `open|in_progress|done`.

## Design notes

- `update_ticket` builds a single `UPDATE` containing only the fields that were sent, so a PATCH never overwrites fields it did not mention.
- Filtering uses a parameterised `WHERE` clause in SQLite instead of filtering in Python.
- `create_app(db_path)` is a factory, so tests build an app on a temporary database.
