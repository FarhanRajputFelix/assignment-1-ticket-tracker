"""Start the FastAPI app inside the Streamlit process (for hosting on Streamlit Cloud).

Streamlit Cloud runs one process, so there is no place to launch `uvicorn` separately.
The UI still talks to the API over HTTP: this just runs uvicorn in a background thread
on localhost. Locally you run uvicorn yourself and this is never used.
"""

import threading
import time
from urllib.parse import urlparse

import uvicorn

from app.main import create_app


def start_embedded_api(base_url: str, db_path: str) -> None:
    port = urlparse(base_url).port or 8000
    server = uvicorn.Server(
        uvicorn.Config(create_app(db_path), host="127.0.0.1", port=port, log_level="warning")
    )
    threading.Thread(target=server.run, daemon=True).start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.1)
