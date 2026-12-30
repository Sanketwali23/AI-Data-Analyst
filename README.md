# AI Data Analyst

<p align="center">
  <strong>Ask business questions in plain English. Get data-backed answers from Microsoft SQL Server using Google Gemini.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Google%20Gemini-AI-4285F4?logo=google&logoColor=white" alt="Google Gemini">
  <img src="https://img.shields.io/badge/Microsoft%20SQL%20Server-CC2927?logo=microsoftsqlserver&logoColor=white" alt="Microsoft SQL Server">
  <img src="https://img.shields.io/badge/SQLAlchemy-ORM-D71F00" alt="SQLAlchemy">
  <img src="https://img.shields.io/badge/SQL%20Safety-Read--only-success" alt="Read-only SQL">
</p>

## Overview

AI Data Analyst is a Python-based, Gemini-powered analytics assistant for an Olist e-commerce database hosted in Microsoft SQL Server. Users ask questions in natural language; Gemini inspects the database structure, generates T-SQL, calls a controlled query tool, and turns the returned records into a concise business answer.

This repository contains the terminal-based MVP. It focuses on the core question-to-SQL workflow; it does not claim a web dashboard or hosted deployment.

## What is implemented

- **Gemini integration:** Google GenAI SDK, function calling and a bounded multi-step agent loop.
- **SQL Server connectivity:** SQLAlchemy and pyodbc with ODBC Driver 18; supports integrated authentication or SQL Server username/password authentication through environment variables.
- **Schema discovery:** Reads SQL Server system catalog metadata to return user tables, columns, primary keys and foreign-key relationships.
- **Natural-language analytics:** Gemini uses the discovered schema and actual query results to answer business questions.
- **Read-only query guard:** SQLGlot parses T-SQL; the tool accepts one SELECT query (including CTEs) and rejects non-SELECT statements, multiple statements and SELECT INTO.
- **Bounded results:** Query output is capped at 50 rows and query length is limited.
- **Terminal output:** Rich formats the thinking state and final answer.
- **Configuration hygiene:** API keys and database credentials are loaded from local environment variables; never commit a real `.env` file.

## How it works

```mermaid
flowchart TD
    A[User asks a business question] --> B[Gemini agent]
    B --> C[Inspect SQL Server schema]
    C --> D[Generate T-SQL SELECT]
    D --> E[Validate read-only SQL]
    E --> F[Execute through SQLAlchemy]
    F --> G[Return up to 50 rows]
    G --> H[Gemini interprets results]
    H --> I[Natural-language answer]
```

1. The user submits a question in the terminal.
2. Gemini calls `get_schema` when it needs the actual table and column definitions.
3. Gemini generates a SQL Server SELECT statement and calls `run_query`.
4. SQLGlot parses the statement and rejects unsupported query shapes.
5. SQLAlchemy executes the accepted query and returns at most 50 rows.
6. Gemini interprets the returned data and provides a direct answer.

## Example questions

- What is the total item revenue from non-cancelled orders?
- Which product categories generate the most revenue?
- What are the top 10 customers by total spending?
- What percentage of delivered orders were delivered late?
- Which states have the highest number of customers?

The actual questions you can answer depend on the tables and columns in the connected database.

## Technology

| Area | Technology |
|---|---|
| Language | Python |
| LLM | Google Gemini |
| LLM integration | Google GenAI SDK, function calling |
| Database | Microsoft SQL Server |
| Database access | SQLAlchemy, pyodbc, ODBC Driver 18 |
| SQL parsing | SQLGlot |
| Terminal UI | Rich |
| Configuration | python-dotenv |
| Tests / CI | unittest, GitHub Actions |

## Project structure

```text
AI-Data-Analyst/
├── agent.py
├── tools.py
├── style.py
├── backend/
│   └── app/
│       └── database/
│           └── connection.py
├── tests/
│   └── test_tools.py
├── .env.example
├── .gitignore
└── requirements.txt
```

## Local setup

### Prerequisites

- Python 3.10+
- Microsoft SQL Server and access to the target database
- Microsoft ODBC Driver 18 for SQL Server
- A Google Gemini API key

### Install

```bash
git clone https://github.com/Sanketwali23/AI-Data-Analyst.git
cd AI-Data-Analyst
python -m venv .venv
```

Activate the virtual environment, then run:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Configure

Copy `.env.example` to `.env` and set your Gemini key, SQL Server host and database. The default connection uses integrated authentication. For SQL Server authentication, set `SQLSERVER_TRUSTED_CONNECTION=false` and provide `SQLSERVER_USERNAME` and `SQLSERVER_PASSWORD`.

### Run

```bash
python agent.py
```

Ask a question at the `You:` prompt. Enter `exit` to close the application.

## Tests

Run the unit tests with:

```bash
python -m unittest discover -s tests -v
```

The tests validate SQL query restrictions and mock database execution, so they do not require a live SQL Server instance or Gemini API key. GitHub Actions runs the test suite on pushes and pull requests to `main`.

## Safety and limitations

- The query tool is designed for read-only analytics. It accepts one parsed SELECT statement and rejects write statements, multiple statements and SELECT INTO.
- **Use a dedicated SQL Server login with SELECT-only permissions** on the analytics database. Application-level validation is an additional safeguard, not a substitute for database permissions.
- Query output is limited to 50 rows. The first 50 rows are returned when a query produces more.
- The repository contains a terminal MVP, not a web frontend, user authentication system, hosted deployment or dashboard.
- Business definitions and table names must be verified against the connected schema. Example questions are illustrative.

## Author

**Sanket Wali** · [GitHub](https://github.com/Sanketwali23) · [LinkedIn](https://www.linkedin.com/in/Sanketwali/)

---

Issues and improvements are welcome through GitHub Issues or Pull Requests.
