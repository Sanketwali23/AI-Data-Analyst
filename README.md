# AI Data Analyst

<p align="center">
  <strong>Ask questions in plain English. Get data-backed answers from an e-commerce database.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/LLM-Google%20Gemini-4285F4?logo=google&logoColor=white" alt="Google Gemini">
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Interface-Terminal-222222" alt="Terminal interface">
  <a href="https://github.com/Sanketwali23/AI-Data-Analyst/actions/workflows/tests.yml"><img src="https://github.com/Sanketwali23/AI-Data-Analyst/actions/workflows/tests.yml/badge.svg" alt="Python tests"></a>
</p>

AI Data Analyst is a Python-based natural-language analytics assistant powered by Google's Gemini API. It translates business questions into read-only SQL queries, executes them against a local sample e-commerce database, and presents the results in concise natural language.

> **Implementation note:** The current repository version uses SQLite and a terminal interface. It does not currently include Microsoft SQL Server connectivity or a web dashboard.

## Key features

- **Natural-language analysis:** Ask business questions without manually writing SQL.
- **Gemini function calling:** Uses Gemini to inspect the schema and request SQL execution.
- **Read-only query execution:** Restricts database access to SELECT queries and read-only CTEs.
- **Query safeguards:** Uses SQLite read-only mode, an authorizer, execution timeout, query-length limit and a 50-row result cap.
- **Synthetic e-commerce data:** Creates sample customers, products, orders and order items.
- **Conversation context:** Supports follow-up questions within the same terminal session.
- **Automated tests:** Tests query behavior, schema inspection and read-only protections.

## How it works

```mermaid
flowchart TD
    A[User asks a business question] --> B[Gemini AI agent]
    B --> C[Inspect database schema]
    C --> D[Generate read-only SQL]
    D --> E[SQLite query tool]
    E --> F[Query results]
    F --> G[Gemini summarizes the answer]
    G --> H[Answer displayed in terminal]
```

## Example questions

- What is the total revenue from delivered orders?
- Which products have the highest sales?
- Who are the top customers by spending?
- How many orders are cancelled?
- Which cities have the most customers?

The answers are based on the locally generated sample database and the SQL produced for each question.

## Technology stack

| Area | Technologies |
|---|---|
| Language | Python |
| AI / LLM | Google Gemini API, Google GenAI SDK |
| Database | SQLite |
| Terminal UI | Rich |
| Configuration | python-dotenv |
| Testing / CI | unittest, GitHub Actions |

## Project structure

```text
AI-Data-Analyst/
├── .github/
│   └── workflows/
│       └── tests.yml       # Automated test workflow
├── tests/
│   └── test_tools.py       # Database tool tests
├── agent.py                # Gemini agent and conversation loop
├── tools.py                # Schema inspection and read-only SQL execution
├── setup_db.py             # Creates and seeds sample e-commerce data
├── style.py                # Terminal output formatting
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
└── README.md
```

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/Sanketwali23/AI-Data-Analyst.git
cd AI-Data-Analyst
```

### 2. Create a virtual environment

**Windows PowerShell**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Gemini

Copy `.env.example` to `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep your real `.env` file private. Never commit API keys.

### 5. Create the sample database

```bash
python setup_db.py
```

The setup script will not overwrite an existing database. To intentionally rebuild the disposable sample database:

```bash
python setup_db.py --reset
```

**Warning:** `--reset` deletes and recreates the configured local sample database.

### 6. Run the assistant

```bash
python agent.py
```

Enter a question at the prompt. Type `exit` to close the application.

## Run tests

```bash
python -m unittest discover -s tests -v
```

GitHub Actions is configured to run the test suite on pushes and pull requests targeting `main`.

## Current scope and limitations

- SQLite is the only supported database in this repository version.
- The application runs in the terminal; no web UI is included.
- The database is synthetic demo data generated locally.
- Query results are limited to 50 rows.
- Automated tests cover local database tools; they do not call the live Gemini API.
- Read-only safeguards are intended for this local prototype and do not replace production database permissions or a full SQL parser.

## Author

**Sanket Wali**

- [GitHub](https://github.com/Sanketwali23)
- [LinkedIn](https://www.linkedin.com/in/sanketwali/)
