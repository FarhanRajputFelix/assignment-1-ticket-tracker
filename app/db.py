import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class TicketDB:
    """Thin SQLite wrapper. All filtering and updates happen in SQL."""

    def __init__(self, db_path: str | Path = "tickets.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def create_ticket(self, title: str, description: str, priority: str) -> dict:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO tickets (title, description, priority, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (title, description, priority, "open", created_at),
            )
            ticket_id = cursor.lastrowid
        return self.get_ticket(ticket_id)

    def list_tickets(self, priority: Optional[str] = None, status: Optional[str] = None) -> list[dict]:
        query = "SELECT * FROM tickets"
        clauses, params = [], []
        if priority:
            clauses.append("priority = ?")
            params.append(priority)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY id DESC"
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def get_ticket(self, ticket_id: int) -> Optional[dict]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None

    def update_ticket(
        self, ticket_id: int, status: Optional[str] = None, priority: Optional[str] = None
    ) -> Optional[dict]:
        """Update only the given fields. Returns None if the ticket does not exist."""
        changes = {"status": status, "priority": priority}
        changes = {column: value for column, value in changes.items() if value is not None}
        if changes:
            assignments = ", ".join(f"{column} = ?" for column in changes)  # column names are fixed above
            with self._connect() as connection:
                connection.execute(
                    f"UPDATE tickets SET {assignments} WHERE id = ?",
                    (*changes.values(), ticket_id),
                )
        return self.get_ticket(ticket_id)

    def delete_ticket(self, ticket_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        return cursor.rowcount > 0
