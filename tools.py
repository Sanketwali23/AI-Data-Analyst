"""Read-only SQL Server tools exposed to Gemini."""
from __future__ import annotations
from typing import Any
import sqlglot
from sqlglot import exp
from google.genai import types
from sqlalchemy import text
from backend.app.database.connection import get_engine

MAX_ROWS = 50
MAX_QUERY_LENGTH = 10_000
QUERY_TIMEOUT_SECONDS = 30
BLOCKED_FUNCTIONS = {"OPENROWSET","OPENDATASOURCE","OPENQUERY","XP_CMDSHELL","SP_OACREATE","SP_OAMETHOD","SP_OASETPROPERTY"}

def _validate_read_only_query(query: str) -> str | None:
    if not isinstance(query, str) or not query.strip():
        return "Error: Empty SQL query."
    if len(query) > MAX_QUERY_LENGTH:
        return f"Error: Query exceeds the {MAX_QUERY_LENGTH:,}-character limit."
    try:
        statements = [s for s in sqlglot.parse(query, read="tsql") if s is not None]
    except sqlglot.errors.ParseError as exc:
        return f"Error: Invalid SQL Server query: {exc}"
    if len(statements) != 1:
        return "Error: Exactly one SQL statement is allowed."
    statement = statements[0]
    if not isinstance(statement, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        return "Error: Only read-only SELECT queries are allowed."
    if statement.find(exp.Into):
        return "Error: SELECT INTO is not allowed."
    for node in statement.walk():
        if isinstance(node, exp.Anonymous) and node.name.upper() in BLOCKED_FUNCTIONS:
            return "Error: A potentially unsafe SQL Server function was blocked."
    return None

def _format_value(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return f"<binary: {len(value)} bytes>"
    return str(value)

def run_query(query: str) -> str:
    """Execute one validated SELECT query and return at most 50 rows."""
    error = _validate_read_only_query(query)
    if error:
        return error
    try:
        with get_engine().connect() as connection:
            result = connection.execute(text(query.strip().rstrip(";")), execution_options={"timeout": QUERY_TIMEOUT_SECONDS})
            if not result.returns_rows:
                return "Error: The query did not return a result set."
            rows = result.mappings().fetchmany(MAX_ROWS + 1)
            if not rows:
                return "Query executed successfully. No records found."
            truncated = len(rows) > MAX_ROWS
            rows = rows[:MAX_ROWS]
            columns = list(rows[0].keys())
            output = ["Columns: " + " | ".join(columns), f"Rows returned: {len(rows)}" + (" (showing first 50)" if truncated else "")]
            for index, row in enumerate(rows, start=1):
                output.append(f"{index}. " + " | ".join(_format_value(row[col]) for col in columns))
            return "\n".join(output)
    except Exception as exc:
        return f"SQL Server query error: {exc}"

def get_schema() -> str:
    """Inspect SQL Server user tables, columns, keys and relationships."""
    query = """
    SELECT s.name AS schema_name, t.name AS table_name, c.column_id,
           c.name AS column_name, ty.name AS data_type, c.max_length,
           c.is_nullable, CASE WHEN pk.column_id IS NULL THEN 0 ELSE 1 END AS is_primary_key,
           fk.referenced_table, fk.referenced_column
    FROM sys.tables t
    JOIN sys.schemas s ON s.schema_id=t.schema_id
    JOIN sys.columns c ON c.object_id=t.object_id
    JOIN sys.types ty ON ty.user_type_id=c.user_type_id
    LEFT JOIN (
      SELECT ic.object_id, ic.column_id FROM sys.indexes i
      JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
      WHERE i.is_primary_key=1
    ) pk ON pk.object_id=c.object_id AND pk.column_id=c.column_id
    LEFT JOIN (
      SELECT fkc.parent_object_id, fkc.parent_column_id,
             OBJECT_NAME(fkc.referenced_object_id) AS referenced_table,
             COL_NAME(fkc.referenced_object_id,fkc.referenced_column_id) AS referenced_column
      FROM sys.foreign_key_columns fkc
    ) fk ON fk.parent_object_id=c.object_id AND fk.parent_column_id=c.column_id
    WHERE t.is_ms_shipped=0 ORDER BY s.name,t.name,c.column_id;
    """
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text(query)).mappings().all()
        if not rows:
            return "No user tables were found in the connected SQL Server database."
        lines, current = [], None
        for row in rows:
            table = f"{row['schema_name']}.{row['table_name']}"
            if table != current:
                current = table
                lines.append(f"\nTable: {table}")
            dtype = row["data_type"]
            if dtype in {"varchar","nvarchar","char","nchar","varbinary"}:
                dtype += "(MAX)" if row["max_length"] == -1 else f"({row['max_length']})"
            nullable = "NULL" if row["is_nullable"] else "NOT NULL"
            key = " PRIMARY KEY" if row["is_primary_key"] else ""
            lines.append(f"- {row['column_name']}: {dtype} {nullable}{key}")
            if row["referenced_table"]:
                lines.append(f"  FK -> {row['referenced_table']}.{row['referenced_column']}")
        return "\n".join(lines).strip()
    except Exception as exc:
        return f"SQL Server schema inspection error: {exc}"

TOOLS = [types.Tool(function_declarations=[
    types.FunctionDeclaration(name="get_schema", description="Inspect SQL Server tables, columns, primary keys and foreign keys before generating SQL.", parameters=types.Schema(type=types.Type.OBJECT, properties={})),
    types.FunctionDeclaration(name="run_query", description="Execute exactly one read-only SQL Server SELECT query and return at most 50 rows.", parameters=types.Schema(type=types.Type.OBJECT, properties={"query": types.Schema(type=types.Type.STRING, description="One SQL Server SELECT statement.")}, required=["query"]))
])]
