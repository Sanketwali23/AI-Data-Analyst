from __future__ import annotations

import os
import sys
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from style import show_answer, start_thinking, stop_thinking
from tools import TOOLS, run_query

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Copy .env.example to .env and add your key."
    )

client = genai.Client(api_key=API_KEY)

# Keep the model configurable because model availability can change.
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_AGENT_TURNS = 8

SYSTEM_PROMPT = """You are a professional data analyst for an online store.
You answer questions using the store's SQLite database.

Rules:
- Inspect the database schema before writing analytical SQL.
- Use run_query only to execute read-only SELECT queries.
- If a query fails, explain the database error to yourself, correct the query,
  and retry within the tool-call limit.
- Revenue and spending exclude cancelled and returned orders unless requested.
- Never invent figures. Every numerical claim must be supported by query results.
- Use previous conversation messages to understand follow-up questions.
- Perform calculations in SQL.
- Give the direct answer first, in concise natural language.
- Do not display SQL, tool arguments, Python objects, or raw database output.
- Do not claim schema-inspection capability unless the schema tool is available.
"""

GEMINI_TOOLS = TOOLS


def _extract_function_calls(model_content: Any) -> list[Any]:
    """Return function calls from a Gemini response content object."""
    return [
        part.function_call
        for part in (getattr(model_content, "parts", None) or [])
        if getattr(part, "function_call", None) is not None
    ]


def run_agent(messages: list[Any]) -> None:
    """Run a bounded Gemini conversation turn, executing supported SQL calls."""
    for _ in range(MAX_AGENT_TURNS):
        start_thinking()
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=GEMINI_TOOLS,
                    max_output_tokens=4096,
                    temperature=0,
                ),
            )
        except Exception as exc:
            show_answer(
                "I couldn't complete that request because the AI service returned "
                f"an error: {exc}"
            )
            return
        finally:
            stop_thinking()

        candidates = getattr(response, "candidates", None) or []
        if not candidates or not getattr(candidates[0], "content", None):
            show_answer("The AI service returned an empty response. Please try again.")
            return

        model_content = candidates[0].content
        messages.append(model_content)
        function_calls = _extract_function_calls(model_content)

        if not function_calls:
            answer = getattr(response, "text", None)
            show_answer(answer or "I couldn't generate a usable answer. Please rephrase.")
            return

        tool_results = []
        for function_call in function_calls:
            if function_call.name != "run_query":
                tool_results.append(
                    types.Part.from_function_response(
                        name=function_call.name,
                        response={"error": "Unsupported tool."},
                    )
                )
                continue

            args = dict(function_call.args or {})
            query = args.get("query")
            if not isinstance(query, str) or not query.strip():
                result = "Error: provide one non-empty SQL query."
            else:
                result = run_query(query)

            tool_results.append(
                types.Part.from_function_response(
                    name=function_call.name,
                    response={"result": result},
                )
            )

        messages.append(types.Content(role="user", parts=tool_results))

    show_answer(
        "I reached the maximum number of analysis steps. "
        "Please narrow the question and try again."
    )


def main() -> None:
    messages: list[Any] = []
    print("AI Data Analyst — type 'exit' to quit.")

    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if question.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if not question:
            continue

        messages.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)],
            )
        )
        run_agent(messages)


if __name__ == "__main__":
    main()
