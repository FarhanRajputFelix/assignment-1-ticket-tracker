"""Streamlit UI for the Mini Ticket Tracker. Talks to the FastAPI backend over HTTP."""

import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from ui.api_client import TicketAPI  # noqa: E402
from ui.embedded_api import start_embedded_api  # noqa: E402

STATUSES = ["open", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]


def format_timestamp(iso_value: str) -> str:
    return datetime.fromisoformat(iso_value).strftime("%d %b %Y, %H:%M UTC")


def error_text(exc: requests.RequestException) -> str:
    response = getattr(exc, "response", None)
    if response is not None and response.status_code == 422:
        return "; ".join(item["msg"] for item in response.json().get("detail", []))
    return str(exc)


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
api = TicketAPI(API_URL)


@st.cache_resource
def ensure_api_running() -> None:
    """If no API answers on localhost (e.g. Streamlit Cloud), run one inside this process."""
    if not api.health() and urlparse(API_URL).hostname in ("127.0.0.1", "localhost"):
        start_embedded_api(API_URL, os.getenv("DB_PATH", "tickets.db"))


ensure_api_running()

st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

if not api.health():
    st.error(f"Cannot reach the API at {api.base_url}. Start it with: uvicorn app.main:app --reload")
    st.stop()

with st.form("create_ticket", clear_on_submit=True):
    st.subheader("New ticket")
    title = st.text_input("Title", placeholder="Add status update controls")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", PRIORITIES, index=1)
    if st.form_submit_button("Create ticket"):
        try:
            api.create_ticket(title, description, priority)
            st.success("Ticket created.")
        except requests.RequestException as exc:
            st.error(error_text(exc))

st.subheader("Tickets")
filter_priority, filter_status = st.columns(2)
priority_filter = filter_priority.selectbox("Filter by priority", ["all"] + PRIORITIES)
status_filter = filter_status.selectbox("Filter by status", ["all"] + STATUSES)

tickets = api.list_tickets(
    priority=None if priority_filter == "all" else priority_filter,
    status=None if status_filter == "all" else status_filter,
)

if not tickets:
    st.info("No tickets found.")

for ticket in tickets:
    with st.container(border=True):
        st.markdown(f"**#{ticket['id']} {ticket['title']}**")
        st.caption(f"Priority: {ticket['priority']} · Created {format_timestamp(ticket['created_at'])}")
        if ticket["description"]:
            st.write(ticket["description"])

        status_col, delete_col = st.columns([3, 1])
        new_status = status_col.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(ticket["status"]),
            key=f"status_{ticket['id']}",
        )
        if new_status != ticket["status"]:
            api.update_ticket(ticket["id"], status=new_status)
            st.rerun()
        if delete_col.button("Delete", key=f"delete_{ticket['id']}"):
            api.delete_ticket(ticket["id"])
            st.rerun()
