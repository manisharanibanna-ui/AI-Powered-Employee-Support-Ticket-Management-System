"""SQLite connection and schema management."""

import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    subject TEXT NOT NULL,
    issue_category TEXT NOT NULL CHECK (
        issue_category IN ('hardware', 'software', 'network', 'access', 'other')
    ),
    description TEXT NOT NULL,
    conversation TEXT NOT NULL DEFAULT '',
    impact TEXT NOT NULL CHECK (
        impact IN ('One user', 'Several users', 'Many users', 'Not sure')
    ),
    urgency TEXT NOT NULL CHECK (
        urgency IN ('No work blocked', 'Some work affected', 'Work blocked', 'Not sure')
    ),
    status TEXT NOT NULL DEFAULT 'Submitted' CHECK (
        status IN ('Submitted', 'In Progress', 'Resolved')
    ),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets(created_at DESC);
"""


def get_db():
    if "db" not in g:
        database = current_app.config["DATABASE"]
        if database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database, timeout=5)
        connection.row_factory = sqlite3.Row
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)


def initialize_database():
    db = get_db()
    db.executescript(SCHEMA)
    columns = {
        row["name"] for row in db.execute("PRAGMA table_info(tickets)").fetchall()
    }
    if "conversation" not in columns:
        db.execute(
            "ALTER TABLE tickets ADD COLUMN conversation TEXT NOT NULL DEFAULT ''"
        )
        db.commit()
