"""Gemini-powered natural-language SQL analyst for SQL Server."""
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
    raise RuntimeError("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")
client = genai.Client(api_key=API_KEY)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_AGENT_TURNS = 6

SYSTEM_PROMPT = """You are an expert AI Data Analyst working with an Olist e-commerce database in Microsoft SQL Server.
Use SQL Server T-SQL and TOP instead of LIMIT. Call get_schema when actual table/column definitions are not established.
Use run_query for every database-derived number. Only issue one read-only SELECT. Never invent tables, columns, figures or insights.
For revenue, use dbo.vw_order_analytics.item_revenue only if schema inspection confirms it; otherwise derive revenue from confirmed order-item columns and state the definition.
Exclude cancelled orders from sales performance unless asked otherwise. Correct failed queries within the tool-call limit.
Answer directly, explain key insights briefly, and never show SQL or raw tool payloads.
"""

def _extract_function_calls(content: Any) -> list[Any]:
    return [part.function_call for part in (getattr(content, "parts", None) or []) if getattr(part, "function_call", None) is not None]

def _execute_tool(call: Any) -> str:
    if call.name == "get_schema":
        return get_schema()
    if call.name == "run_query":
        return run_query((call.args or {}).get("query", ""))
    return f"Error: unsupported tool '{call.name}'."

def run_agent(messages: list[Any]) -> str:
    for _ in range(MAX_AGENT_TURNS):
        start_thinking()
        try:
            response = client.models.generate_content(model=MODEL, contents=messages, config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, tools=TOOLS, max_output_tokens=4096, temperature=0))
        except Exception as exc:
            answer = f"AI service error: {exc}"
            show_answer(answer)
            return answer
        finally:
            stop_thinking()
        candidates = getattr(response, "candidates", None) or []
        content = candidates[0].content if candidates else None
        if content is None:
            answer = getattr(response, "text", None) or "The AI service returned an empty response."
            show_answer(answer)
            return answer
        messages.append(content)
        calls = _extract_function_calls(content)
        if not calls:
            answer = getattr(response, "text", None) or "No answer was generated."
            show_answer(answer)
            return answer
        parts = [types.Part.from_function_response(name=call.name, response={"result": _execute_tool(call)}) for call in calls]
        messages.append(types.Content(role="user", parts=parts))
    answer = "I reached the analysis-step limit. Please narrow the question and try again."
    show_answer(answer)
    return answer

def main() -> None:
    messages: list[Any] = []
    print("\nAI DATA ANALYST — Gemini + Microsoft SQL Server\nType 'exit' to quit.\n")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if question.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if question:
            messages.append(types.Content(role="user", parts=[types.Part.from_text(text=question)]))
            run_agent(messages)

if __name__ == "__main__":
    main()
