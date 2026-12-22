"""Business rules. Knows nothing about HTTP."""
import sqlite3

from . import repository


class TicketNotFound(Exception):
    pass


class TicketClosed(Exception):
    pass


def create_ticket(conn: sqlite3.Connection, data: dict) -> dict:
    with conn:  # one transaction: commit on success, roll back on error
        customer_id = repository.upsert_customer(
            conn, data["customer_name"], data["customer_email"].lower()
        )
        ticket_id = repository.insert_ticket(
            conn, customer_id, data["subject"], data["category"], data["priority"], "open"
        )
    return get_ticket(conn, ticket_id)


def get_ticket(conn: sqlite3.Connection, ticket_id: int) -> dict:
    ticket = repository.get_ticket(conn, ticket_id)
    if ticket is None:
        raise TicketNotFound(ticket_id)
    return ticket


def update_ticket(conn: sqlite3.Connection, ticket_id: int, changes: dict) -> dict:
    """A closed ticket can only change if the same request reopens it."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")  # lock before reading, so the rule cannot be raced
        current = get_ticket(conn, ticket_id)
        if current["status"] == "closed" and changes.get("status") not in ("open", "pending"):
            raise TicketClosed(ticket_id)
        repository.update_ticket(conn, ticket_id, changes)
    return get_ticket(conn, ticket_id)
