from __future__ import annotations

import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from google.genai import types

DB_FILE = Path(
    os.getenv("AI_DATA_ANALYST_DB", str(Path(__file__).resolve().parent / "store.db"))
).expanduser()

MAX_ROWS = 50
MAX_QUERY_LENGTH = 10_000
QUERY_TIMEOUT_SECONDS = 8


def _database_uri() -> str:
    """Return a read-only SQLite URI for the configured database file."""
    return DB_FILE.resolve().as_uri() + "?mode=ro"


def connect() -> sqlite3.Connection:
    """Open the configured SQLite database in read-only mode."""
    if not DB_FILE.is_file():
        raise FileNotFoundError(
            f"Database not found: {DB_FILE}. Run 'python setup_db.py' first."
        )

    connection = sqlite3.connect(
        _database_uri(),
        uri=True,
        timeout=5,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def _read_only_authorizer(
    action: int,
    arg1: str | None,
    arg2: str | None,
    database_name: str | None,
    trigger_name: str | None,
) -> int:
    """Allow SELECT/read operations only; deny database changes and PRAGMAs."""
    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
    }

    recursive_action = getattr(sqlite3, "SQLITE_RECURSIVE", None)
    if recursive_action is not None:
        allowed_actions.add(recursive_action)

    if action not in allowed_actions:
        return sqlite3.SQLITE_DENY

    # Do not allow potentially dangerous extension/file-writing functions.
    if action == sqlite3.SQLITE_FUNCTION:
        function_name = (arg2 or arg1 or "").lower()
        if function_name in {"load_extension", "writefile"}:
            return sqlite3.SQLITE_DENY

    return sqlite3.SQLITE_OK


def _format_value(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return f"<binary: {len(value)} bytes>"
    return str(value)


def run_query(query: str) -> str:
    """Execute one read-only SELECT/CTE query and return a bounded text result."""
    if not isinstance(query, str) or not query.strip():
        return "Error: provide one non-empty SQL query."

    query = query.strip()
    if len(query) > MAX_QUERY_LENGTH:
        return f"Error: query exceeds the {MAX_QUERY_LENGTH:,}-character limit."

    if not re.match(r"^(SELECT|WITH)\b", query, flags=re.IGNORECASE):
        return "Error: only SELECT queries and read-only CTE queries are allowed."

    connection: sqlite3.Connection | None = None
    started_at = time.monotonic()

    try:
        connection = connect()
        connection.set_authorizer(_read_only_authorizer)
        connection.set_progress_handler(
            lambda: 1 if time.monotonic() - started_at > QUERY_TIMEOUT_SECONDS else 0,
            1_000,
        )

        cursor = connection.execute(query)
        columns = [description[0] for description in (cursor.description or [])]
        if not columns:
            return "Error: the query did not return a result set."

        rows = cursor.fetchmany(MAX_ROWS + 1)
        truncated = len(rows) > MAX_ROWS
        rows = rows[:MAX_ROWS]

        if not rows:
            return "Query completed successfully. No rows matched."

        output = [
            "Columns: " + " | ".join(columns),
            f"Rows returned: {len(rows)}" + (" (showing first 50)" if truncated else ""),
        ]
        for index, row in enumerate(rows, start=1):
            values = " | ".join(_format_value(row[column]) for column in columns)
            output.append(f"{index}. {values}")

        return "\n".join(output)

    except sqlite3.OperationalError as exc:
        message = str(exc)
        if "interrupted" in message.lower():
            return f"Error: query exceeded the {QUERY_TIMEOUT_SECONDS}-second execution limit."
        if "not authorized" in message.lower():
            return "Error: the query attempted an operation that is not permitted."
        return f"SQL error: {message}"
    except sqlite3.Error as exc:
        return f"SQL error: {exc}"
    except OSError as exc:
        return f"Database error: {exc}"
    finally:
        if connection is not None:
            connection.close()


def get_schema() -> str:
    """Return table definitions without exposing table data."""
    connection: sqlite3.Connection | None = None
    try:
        connection = connect()
        connection.set_authorizer(_read_only_authorizer)
        cursor = connection.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )
        rows = cursor.fetchall()
        if not rows:
            return "No application tables were found in the database."

        return "\n\n".join(
            f"Table: {row['name']}\n{row['sql'] or '(definition unavailable)'}"
            for row in rows
        )
    except (sqlite3.Error, OSError) as exc:
        return f"Schema inspection error: {exc}"
    finally:
        if connection is not None:
            connection.close()


TOOLS = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_schema",
                description=(
                    "Inspect the SQLite database schema. Call this before generating "
                    "SQL so you use the actual table and column names."
                ),
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "scope": {
                            "type": "STRING",
                            "description": "Use all to return all application tables.",
                            "enum": ["all"],
                        }
                    },
                },
            ),
            types.FunctionDeclaration(
                name="run_query",
                description=(
                    "Execute one read-only SQLite SELECT or CTE query and return "
                    "up to 50 rows. Database changes and multiple statements are blocked."
                ),
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "query": {
                            "type": "STRING",
                            "description": "One read-only SQLite SELECT query",
                        }
                    },
                    "required": ["query"],
                },
            ),
        ]
    )
]
