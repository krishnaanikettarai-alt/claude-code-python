
import argparse
import os
import sys

from openai import OpenAI

# CodeCrafters sets OPENROUTER_API_KEY and OPENROUTER_BASE_URL
# when it runs your tests.
# To run locally, set OPENROUTER_API_KEY to your own OpenRouter key.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv(
    "OPENROUTER_BASE_URL",
    default="https://openrouter.ai/api/v1"
)

# CodeCrafters sets OPENROUTER_MODEL when running tests.
MODEL = os.getenv(
    "OPENROUTER_MODEL",
    default="anthropic/claude-haiku-4.5"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", required=True)
    args = parser.parse_args()

    if not API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "CodeCrafters sets it when you run "
            "`codecrafters test` or `codecrafters submit`. "
            "To run your program directly, set it to your "
            "own OpenRouter key."
        )

    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL
    )

    chat = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": args.p}
        ],
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    print(
        "Logs from your program will appear here!",
        file=sys.stderr
    )

    print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
