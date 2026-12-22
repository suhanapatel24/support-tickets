"""Load a ticket file into the database: python -m api.seed data/tickets.json"""
import os
import sqlite3
import sys

from tickets.loader import TicketFileError, load_tickets

from . import repository


def seed(json_path: str, db_path: str) -> int:
    tickets = load_tickets(json_path)
    repository.init_db(db_path)
    conn = repository.connect(db_path)
    try:
        with conn:  # all or nothing
            for t in tickets:
                customer_id = repository.upsert_customer(conn, t.customer_name, t.customer_email.lower())
                repository.insert_ticket(conn, customer_id, t.subject, t.category,
                                         t.priority, t.status, ticket_id=t.id)
    finally:
        conn.close()
    return len(tickets)


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Usage: python -m api.seed <tickets.json>", file=sys.stderr)
        return 2
    try:
        count = seed(argv[0], os.environ.get("TICKETS_DB", "tickets.db"))
    except TicketFileError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except sqlite3.IntegrityError:
        print("Error: these ticket ids are already in the database", file=sys.stderr)
        return 1
    print(f"Loaded {count} tickets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
