from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from style import show_answer, start_thinking, stop_thinking
from tools import TOOLS, get_schema, run_query

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Copy .env.example to .env and add your key."
    )

client = genai.Client(api_key=API_KEY)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_AGENT_TURNS = 8

SYSTEM_PROMPT = """You are a professional data analyst for an online store.
You answer questions using the store's SQLite database.

Rules:
- Always call get_schema before writing SQL in a new conversation.
- Use run_query only to execute read-only SELECT or CTE queries.
- If a query fails, use the error to correct it and retry within the tool-call limit.
- Revenue and spending exclude cancelled and returned orders unless requested otherwise.
- Never invent figures. Every numerical claim must be supported by query results.
- Use previous conversation messages to understand follow-up questions.
- Perform calculations in SQL.
- Give the direct answer first, in concise natural language.
- Do not display SQL, tool arguments, Python objects, or raw database output.
"""

GEMINI_TOOLS = TOOLS


def _extract_function_calls(model_content: Any) -> list[Any]:
    """Return function calls from a Gemini response content object."""
    return [
        part.function_call
        for part in (getattr(model_content, "parts", None) or [])
        if getattr(part, "function_call", None) is not None
    ]


def _execute_tool(function_call: Any) -> str:
    """Dispatch a supported Gemini tool call and return its text result."""
    if function_call.name == "get_schema":
        return get_schema()

    if function_call.name == "run_query":
        args = function_call.args or {}
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            return "Error: provide one non-empty SQL query."
        return run_query(query)

    return f"Error: unsupported tool '{function_call.name}'."


def run_agent(messages: list[Any]) -> None:
    """Run a bounded Gemini conversation turn and execute supported SQL calls."""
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
            result = _execute_tool(function_call)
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
