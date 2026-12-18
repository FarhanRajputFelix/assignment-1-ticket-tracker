"""Streamlit UI for the Mini Ticket Tracker. Talks to the FastAPI backend over HTTP."""

import os
import sys
from datetime import datetime
from html import escape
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

INK, MUTED, ACCENT = "#0F172A", "#64748B", "#4F46E5"
PRIORITY_COLORS = {"low": "#14B8A6", "medium": "#F59E0B", "high": "#EF4444"}
STATUS_COLORS = {"open": "#0EA5E9", "in_progress": "#F59E0B", "done": "#10B981"}
STATUS_LABELS = {"open": "Open", "in_progress": "In progress", "done": "Done"}

st.set_page_config(page_title="Mini Ticket Tracker", page_icon="🎫", layout="centered")

st.markdown(
    f"""
    <style>
    .block-container {{ padding-top: 4rem; max-width: 900px; }}
    .hero {{
        background: linear-gradient(120deg, #1E1B4B 0%, #4F46E5 55%, #0EA5E9 100%);
        border-radius: 20px; padding: 2rem 2.2rem; color: #fff; margin-bottom: 1.2rem;
        box-shadow: 0 12px 30px rgba(79,70,229,.25);
    }}
    .hero h1 {{ margin: 0; font-size: 2.2rem; font-weight: 800; letter-spacing: -.02em; color: #fff; }}
    .hero p {{ margin: .5rem 0 0; opacity: .9; }}
    .pill {{ display:inline-block; background: rgba(255,255,255,.16); border-radius: 999px;
             padding: .2rem .8rem; font-size: .78rem; margin: 0 .4rem .8rem 0; }}
    .kpi {{ background:#fff; border-radius:16px; padding:.9rem 1.1rem; border:1px solid #E5E7EF;
            border-top:4px solid var(--c); box-shadow: 0 2px 8px rgba(15,23,42,.04); }}
    .kpi .label {{ color:{MUTED}; font-size:.75rem; text-transform:uppercase; letter-spacing:.06em; }}
    .kpi .value {{ color:{INK}; font-size:1.8rem; font-weight:800; line-height:1.2; }}
    .progress {{ background:#E5E7EF; height:10px; border-radius:99px; overflow:hidden; margin:.9rem 0 .3rem; }}
    .progress > div {{ height:100%; background: linear-gradient(90deg,#4F46E5,#10B981); border-radius:99px; }}
    .t-title {{ font-weight:700; font-size:1.08rem; color:{INK}; }}
    .t-id {{ color:{MUTED}; font-weight:500; }}
    .t-desc {{ color:#334155; margin:.35rem 0 .1rem; }}
    .t-meta {{ color:{MUTED}; font-size:.82rem; margin-top:.3rem; }}
    .chip {{ display:inline-block; border-radius:999px; padding:.12rem .7rem; font-size:.74rem;
             font-weight:700; color:#fff; margin-right:.4rem; }}
    div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {{
        background:#fff; border-radius:16px; }}
    div[data-testid="stVerticalBlockBorderWrapper"] {{ border:1px solid #E5E7EF;
        box-shadow: 0 2px 8px rgba(15,23,42,.04); }}
    </style>
    """,
    unsafe_allow_html=True,
)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
api = TicketAPI(API_URL)


@st.cache_resource
def ensure_api_running() -> None:
    """If no API answers on localhost (e.g. Streamlit Cloud), run one inside this process."""
    if not api.health() and urlparse(API_URL).hostname in ("127.0.0.1", "localhost"):
        start_embedded_api(API_URL, os.getenv("DB_PATH", "tickets.db"))


ensure_api_running()

st.markdown(
    """
    <div class="hero">
        <span class="pill">FastAPI</span><span class="pill">SQLite</span>
        <span class="pill">Pydantic</span><span class="pill">Streamlit</span>
        <h1>Mini Ticket Tracker</h1>
        <p>Create tickets, move them from open to done, and keep an eye on what is left.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not api.health():
    st.error(f"Cannot reach the API at {api.base_url}. Start it with: uvicorn app.main:app --reload")
    st.stop()

all_tickets = api.list_tickets()
counts = {status: sum(t["status"] == status for t in all_tickets) for status in STATUSES}
total = len(all_tickets)

kpi_cols = st.columns(4)
for column, (label, value, color) in zip(
    kpi_cols,
    [("Total", total, ACCENT), ("Open", counts["open"], STATUS_COLORS["open"]),
     ("In progress", counts["in_progress"], STATUS_COLORS["in_progress"]),
     ("Done", counts["done"], STATUS_COLORS["done"])],
):
    column.markdown(
        f'<div class="kpi" style="--c:{color}"><div class="label">{label}</div>'
        f'<div class="value">{value}</div></div>',
        unsafe_allow_html=True,
    )

done_pct = round(100 * counts["done"] / total) if total else 0
st.markdown(
    f'<div class="progress"><div style="width:{done_pct}%"></div></div>'
    f'<div class="t-meta">{done_pct}% of tickets completed</div>',
    unsafe_allow_html=True,
)
st.write("")

with st.expander("➕ New ticket", expanded=total == 0):
    with st.form("create_ticket", clear_on_submit=True, border=False):
        title = st.text_input("Title", placeholder="Add status update controls")
        description = st.text_area("Description", placeholder="Optional context")
        priority = st.selectbox("Priority", PRIORITIES, index=1)
        if st.form_submit_button("Create ticket", type="primary"):
            try:
                api.create_ticket(title, description, priority)
                st.success("Ticket created.")
                st.rerun()
            except requests.RequestException as exc:
                st.error(error_text(exc))

st.markdown("#### Tickets")
filter_priority, filter_status = st.columns(2)
priority_filter = filter_priority.selectbox("Filter by priority", ["all"] + PRIORITIES)
status_filter = filter_status.selectbox("Filter by status", ["all"] + STATUSES, format_func=lambda v: STATUS_LABELS.get(v, "All"))

tickets = api.list_tickets(
    priority=None if priority_filter == "all" else priority_filter,
    status=None if status_filter == "all" else status_filter,
)

if not tickets:
    st.info("No tickets found. Create one above to get started.")

for ticket in tickets:
    with st.container(border=True):
        description_html = f'<div class="t-desc">{escape(ticket["description"])}</div>' if ticket["description"] else ""
        st.markdown(
            f"""
            <div class="t-title">{escape(ticket['title'])} <span class="t-id">#{ticket['id']}</span></div>
            <div style="margin-top:.4rem">
              <span class="chip" style="background:{PRIORITY_COLORS[ticket['priority']]}">{ticket['priority'].upper()}</span>
              <span class="chip" style="background:{STATUS_COLORS[ticket['status']]}">{STATUS_LABELS[ticket['status']]}</span>
            </div>
            {description_html}
            <div class="t-meta">Created {format_timestamp(ticket['created_at'])}</div>
            """,
            unsafe_allow_html=True,
        )
        status_col, delete_col = st.columns([3, 1], vertical_alignment="bottom")
        new_status = status_col.selectbox(
            "Move to",
            STATUSES,
            index=STATUSES.index(ticket["status"]),
            format_func=STATUS_LABELS.get,
            key=f"status_{ticket['id']}",
        )
        if new_status != ticket["status"]:
            api.update_ticket(ticket["id"], status=new_status)
            st.rerun()
        if delete_col.button("🗑 Delete", key=f"delete_{ticket['id']}", width="stretch"):
            api.delete_ticket(ticket["id"])
            st.rerun()
