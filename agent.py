
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tools import TOOLS, run_query
from style import start_thinking, stop_thinking, show_answer
import os

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are a professional data analyst for an online store.
You answer questions using the store's SQLite database.

How to work:
- Always inspect the database schema before writing SQL.
- Use the run_query tool to execute SQL queries.
- If a query fails, read the error, correct it and try again.
- Revenue and spending exclude cancelled and returned orders unless requested otherwise.
- Never invent numbers. Every number must come from query results.
- Use previous conversation messages to understand follow-up questions.
- Perform all calculations using SQL.

Answer format:
- Give the direct answer first.
- Use simple, natural language.
- Include the actual figures from the database.
- Use a small table only when multiple rows need to be presented.
- Do not show SQL queries, function calls, tool arguments, Python dictionaries or raw database results.
- Do not explain your internal working.
- Keep answers concise and relevant.
"""

GEMINI_TOOLS = TOOLS


def run_agent(messages):

    while True:

        start_thinking()

        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=GEMINI_TOOLS,
                    max_output_tokens=4096,
                    temperature=0
                )
            )

        finally:
            stop_thinking()

        model_content = response.candidates[0].content

        messages.append(model_content)

        function_calls = [
            part.function_call
            for part in model_content.parts
            if part.function_call is not None
        ]

        # Display only the final answer
        if not function_calls:

            if response.text:
                show_answer(response.text)

            return

        # Execute SQL tools internally
        tool_results = []

        for function_call in function_calls:

            if function_call.name == "run_query":

                args = function_call.args

                # Handle both query and queries argument formats
                queries = args.get("query") or args.get("queries")

                if isinstance(queries, str):
                    queries = [queries]

                if not queries:
                    result = "Error: No SQL query was provided."

                else:
                    results = []

                    for query in queries:
                        result = run_query(query)
                        results.append(result)

                    result = "\n".join(results)

                tool_results.append(
                    types.Part.from_function_response(
                        name=function_call.name,
                        response={"result": result}
                    )
                )

        if tool_results:
            messages.append(
                types.Content(
                    role="user",
                    parts=tool_results
                )
            )


def main():

    messages = []

    while True:

        question = input("You: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if not question:
            continue

        messages.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)]
            )
        )

        run_agent(messages)


if __name__ == "__main__":
    main()
