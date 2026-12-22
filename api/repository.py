"""Persistence: the only module that contains SQL."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    subject     TEXT NOT NULL,
    category    TEXT NOT NULL,
    priority    TEXT NOT NULL,
    status      TEXT NOT NULL
);
"""

SELECT_JOINED = """
SELECT t.id, c.name AS customer_name, c.email AS customer_email,
       t.subject, t.category, t.priority, t.status
FROM tickets AS t
JOIN customers AS c ON c.id = t.customer_id
"""

UPDATABLE = ("category", "priority", "status")


def connect(path: str) -> sqlite3.Connection:
    # FastAPI may open and use a connection on different worker threads.
    # Each request still gets its own connection, so it is never shared.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> None:
    conn = connect(path)
    conn.executescript(SCHEMA)
    conn.close()


def upsert_customer(conn: sqlite3.Connection, name: str, email: str) -> int:
    conn.execute(
        "INSERT INTO customers (name, email) VALUES (?, ?) ON CONFLICT(email) DO NOTHING",
        (name, email),
    )
    return conn.execute("SELECT id FROM customers WHERE email = ?", (email,)).fetchone()["id"]


def insert_ticket(conn: sqlite3.Connection, customer_id: int, subject: str,
                  category: str, priority: str, status: str,
                  ticket_id: int | None = None) -> int:
    cursor = conn.execute(
        "INSERT INTO tickets (id, customer_id, subject, category, priority, status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (ticket_id, customer_id, subject, category, priority, status),
    )
    return cursor.lastrowid


def list_tickets(conn: sqlite3.Connection, status: str | None,
                 limit: int, offset: int) -> list[dict]:
    where, params = ("WHERE t.status = ?", [status]) if status else ("", [])
    rows = conn.execute(
        f"{SELECT_JOINED} {where} ORDER BY t.id LIMIT ? OFFSET ?", [*params, limit, offset]
    )
    return [dict(row) for row in rows]


def get_ticket(conn: sqlite3.Connection, ticket_id: int) -> dict | None:
    row = conn.execute(f"{SELECT_JOINED} WHERE t.id = ?", (ticket_id,)).fetchone()
    return dict(row) if row else None


def update_ticket(conn: sqlite3.Connection, ticket_id: int, changes: dict) -> bool:
    # Column names cannot be SQL parameters, so only allow known ones.
    if not changes or not set(changes) <= set(UPDATABLE):
        raise ValueError("unsupported update")
    assignments = ", ".join(f"{column} = ?" for column in changes)
    cursor = conn.execute(
        f"UPDATE tickets SET {assignments} WHERE id = ?", [*changes.values(), ticket_id]
    )
    return cursor.rowcount == 1
