# AI Data Analyst

<p align="center">
  <strong>A Gemini-powered assistant that turns natural-language business questions into SQL queries and data-backed answers.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Google%20Gemini-AI-4285F4?logo=google&logoColor=white" alt="Google Gemini">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Rich-Terminal%20UI-222222" alt="Rich terminal UI">
  <a href="https://github.com/Sanketwali23/AI-Data-Analyst/actions/workflows/tests.yml"><img src="https://github.com/Sanketwali23/AI-Data-Analyst/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
</p>

## Project overview

AI Data Analyst is a Python application that lets users explore e-commerce data by asking questions in plain English instead of writing SQL manually. It uses Google's Gemini API to understand the question, inspect the database schema, generate an appropriate SQL query, and interpret the returned data as a clear answer.

The project brings together LLM-based reasoning, database interaction and controlled query execution in one terminal-based analytics workflow.

## What I built

- **Natural-language to SQL:** Integrated Google Gemini function calling so business questions can be translated into SQL and executed through database tools.
- **Database schema inspection:** Built a tool that retrieves table and column information, allowing the agent to understand the available data before querying it.
- **Read-only SQL execution:** Implemented a query tool that supports SELECT statements and read-only CTEs while blocking data modification operations.
- **Query safety controls:** Added SQLite read-only connections, an authorizer, query length and execution-time limits, and a maximum result size.
- **Sample e-commerce database:** Created a database setup script that generates sample customer, product, order and order-item data for analysis.
- **Answer generation:** Connected query results back to Gemini so users receive concise, natural-language explanations instead of raw tool output.
- **Terminal experience:** Used Rich to format responses and provide a cleaner command-line interaction.
- **Automated testing:** Added unit tests for query execution, schema retrieval and restrictions against write operations, along with a GitHub Actions test workflow.

## How it works

```mermaid
flowchart TD
    A[User asks a business question] --> B[Gemini agent]
    B --> C[Inspect database schema]
    C --> D[Generate SQL query]
    D --> E[Read-only query execution]
    E --> F[Database results]
    F --> G[Gemini interprets results]
    G --> H[Natural-language answer]
```

## Example questions

- What is the total revenue from delivered orders?
- Which products generate the highest sales?
- Who are the top customers by spending?
- How many orders are cancelled?
- Which cities have the most customers?

## Technology stack

| Component | Technology |
|---|---|
| Programming language | Python |
| AI model | Google Gemini |
| AI integration | Google GenAI SDK, function calling |
| Database | SQLite |
| Terminal interface | Rich |
| Environment configuration | python-dotenv |
| Testing and CI | unittest, GitHub Actions |

## Repository structure

```text
AI-Data-Analyst/
├── .github/workflows/tests.yml
├── tests/test_tools.py
├── agent.py
├── tools.py
├── setup_db.py
├── style.py
├── requirements.txt
└── .env.example
```

## Current implementation

The version in this repository currently uses a local SQLite database and a terminal interface. The e-commerce data is generated for demonstration and testing. Microsoft SQL Server connectivity and a web dashboard are not part of this version.

---

**Sanket Wali** · [GitHub](https://github.com/Sanketwali23) · [LinkedIn](https://www.linkedin.com/in/sanketwali/)
