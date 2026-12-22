"""HTTP layer: translate requests into service calls and errors into status codes."""
import os
import sqlite3
from typing import Annotated, Iterator

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse

from . import repository, service
from .schemas import Status, TicketCreate, TicketOut, TicketUpdate


def create_app(db_path: str | None = None) -> FastAPI:
    db_path = db_path or os.environ.get("TICKETS_DB", "tickets.db")
    repository.init_db(db_path)
    app = FastAPI(title="Support Tickets API")

    def get_db() -> Iterator[sqlite3.Connection]:
        conn = repository.connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    Database = Annotated[sqlite3.Connection, Depends(get_db)]
    # The upper bound is SQLite's largest integer.
    TicketId = Annotated[int, Path(ge=1, le=2**63 - 1)]

    @app.exception_handler(service.TicketNotFound)
    def not_found(request: Request, error: service.TicketNotFound):
        return JSONResponse({"detail": "Ticket not found"}, status_code=404)

    @app.exception_handler(service.TicketClosed)
    def closed(request: Request, error: service.TicketClosed):
        return JSONResponse({"detail": "Reopen the ticket before changing it"}, status_code=409)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/tickets", response_model=TicketOut, status_code=201)
    def create(body: TicketCreate, db: Database):
        return service.create_ticket(db, body.model_dump())

    @app.get("/tickets", response_model=list[TicketOut])
    def list_all(
        db: Database,
        status: Status | None = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
        offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    ):
        return repository.list_tickets(db, status, limit, offset)

    @app.get("/tickets/{ticket_id}", response_model=TicketOut)
    def detail(ticket_id: TicketId, db: Database):
        return service.get_ticket(db, ticket_id)

    @app.patch("/tickets/{ticket_id}", response_model=TicketOut)
    def update(ticket_id: TicketId, body: TicketUpdate, db: Database):
        return service.update_ticket(db, ticket_id, body.model_dump(exclude_unset=True))

    return app
