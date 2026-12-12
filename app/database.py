"""SQLite persistence for customer support tickets."""

import secrets
import sqlite3
from datetime import datetime, timezone

from app.config import database_path


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(database_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS support_tickets (
                ticket_number TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Unresolved'
                    CHECK (status IN ('Unresolved', 'In Progress', 'Resolved')),
                created_at TEXT NOT NULL
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS interaction_logs (
                interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                message TEXT NOT NULL,
                category TEXT NOT NULL,
                sentiment TEXT NOT NULL,
                response TEXT NOT NULL,
                ticket_number TEXT,
                agent_path TEXT NOT NULL,
                prompt_trace TEXT NOT NULL,
                success INTEGER NOT NULL,
                user_feedback INTEGER
            )"""
        )


def create_ticket(customer_name: str, message: str) -> str:
    """Create an unresolved ticket with a unique, zero-padded six-digit ID."""
    initialize_database()
    with get_connection() as connection:
        for _ in range(100):
            ticket_number = f"{secrets.randbelow(1_000_000):06d}"
            try:
                connection.execute(
                    """INSERT INTO support_tickets
                       (ticket_number, customer_name, message, status, created_at)
                       VALUES (?, ?, ?, 'Unresolved', ?)""",
                    (ticket_number, customer_name.strip() or "Customer", message,
                     datetime.now(timezone.utc).isoformat(timespec="seconds")),
                )
                return ticket_number
            except sqlite3.IntegrityError:
                continue
    raise RuntimeError("Could not allocate a unique ticket number. Please try again.")


def get_ticket(ticket_number: str) -> dict | None:
    initialize_database()
    with get_connection() as connection:
        row = connection.execute(
            "SELECT ticket_number, customer_name, message, status, created_at "
            "FROM support_tickets WHERE ticket_number = ?",
            (ticket_number,),
        ).fetchone()
    return dict(row) if row else None


def list_tickets(limit: int = 100) -> list[dict]:
    initialize_database()
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT ticket_number, customer_name, message, status, created_at "
            "FROM support_tickets ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def update_ticket_status(ticket_number: str, status: str) -> bool:
    if status not in {"Unresolved", "In Progress", "Resolved"}:
        raise ValueError("Unsupported ticket status.")
    with get_connection() as connection:
        cursor = connection.execute(
            "UPDATE support_tickets SET status = ? WHERE ticket_number = ?",
            (status, ticket_number),
        )
    return cursor.rowcount > 0


def log_interaction(*, customer_name: str, message: str, category: str,
                    sentiment: str, response: str, ticket_number: str | None,
                    agent_path: str, prompt_trace: str, success: bool) -> int:
    initialize_database()
    with get_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO interaction_logs
               (created_at, customer_name, message, category, sentiment, response,
                ticket_number, agent_path, prompt_trace, success)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), customer_name,
             message, category, sentiment, response, ticket_number, agent_path,
             prompt_trace, int(success)),
        )
        return int(cursor.lastrowid)


def list_interactions(limit: int = 500) -> list[dict]:
    initialize_database()
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM interaction_logs ORDER BY interaction_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def record_user_feedback(interaction_id: int, helpful: bool) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "UPDATE interaction_logs SET user_feedback = ? WHERE interaction_id = ?",
            (int(helpful), interaction_id),
        )
    return cursor.rowcount > 0
