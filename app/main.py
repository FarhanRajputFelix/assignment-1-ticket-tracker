import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Response

from app.db import TicketDB
from app.schemas import Priority, Status, Ticket, TicketCreate, TicketUpdate


def create_app(db_path: str = "tickets.db") -> FastAPI:
    app = FastAPI(title="Mini Ticket Tracker")
    db = TicketDB(db_path)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/tickets", response_model=Ticket, status_code=201)
    def create_ticket(payload: TicketCreate) -> dict:
        return db.create_ticket(payload.title, payload.description, payload.priority.value)

    @app.get("/tickets", response_model=list[Ticket])
    def list_tickets(
        priority: Optional[Priority] = Query(default=None),
        status: Optional[Status] = Query(default=None),
    ) -> list[dict]:
        return db.list_tickets(
            priority=priority.value if priority else None,
            status=status.value if status else None,
        )

    @app.patch("/tickets/{ticket_id}", response_model=Ticket)
    def update_ticket(ticket_id: int, payload: TicketUpdate) -> dict:
        updated = db.update_ticket(
            ticket_id,
            status=payload.status.value if payload.status else None,
            priority=payload.priority.value if payload.priority else None,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return updated

    @app.delete("/tickets/{ticket_id}", status_code=204)
    def delete_ticket(ticket_id: int) -> Response:
        if not db.delete_ticket(ticket_id):
            raise HTTPException(status_code=404, detail="Ticket not found")
        return Response(status_code=204)

    return app


app = create_app(os.getenv("DB_PATH", "tickets.db"))
