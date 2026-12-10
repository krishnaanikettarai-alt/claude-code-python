
import argparse
import json
import os
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv(
    "OPENROUTER_BASE_URL",
    default="https://openrouter.ai/api/v1"
)
MODEL = os.getenv(
    "OPENROUTER_MODEL",
    default="anthropic/claude-haiku-4.5"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", required=True)
    args = parser.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set.")

    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL
    )

    chat = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": args.p}
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "The path to the file to read"
                            }
                        },
                        "required": ["file_path"]
                    }
                }
            }
        ]
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    message = chat.choices[0].message

    # Check whether the LLM requested a tool
    if message.tool_calls:
        tool_call = message.tool_calls[0]

        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)

        if function_name == "Read":
            file_path = arguments["file_path"]

            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            print(content)

    else:
        # No tool call: print the LLM's text response
        print(message.content)


if __name__ == "__main__":
    main()
