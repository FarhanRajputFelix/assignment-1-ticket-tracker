"""Small HTTP client so the UI only ever talks to the FastAPI backend."""

from typing import Optional

import requests


class TicketAPI:
    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs):
        response = requests.request(method, f"{self.base_url}{path}", timeout=self.timeout, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else None

    def health(self) -> bool:
        try:
            return self._request("GET", "/health") == {"status": "ok"}
        except requests.RequestException:
            return False

    def list_tickets(self, priority: Optional[str] = None, status: Optional[str] = None) -> list[dict]:
        params = {k: v for k, v in {"priority": priority, "status": status}.items() if v}
        return self._request("GET", "/tickets", params=params)

    def create_ticket(self, title: str, description: str, priority: str) -> dict:
        return self._request("POST", "/tickets", json={"title": title, "description": description, "priority": priority})

    def update_ticket(self, ticket_id: int, **fields) -> dict:
        return self._request("PATCH", f"/tickets/{ticket_id}", json=fields)

    def delete_ticket(self, ticket_id: int) -> None:
        self._request("DELETE", f"/tickets/{ticket_id}")
