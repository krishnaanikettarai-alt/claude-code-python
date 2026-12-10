
import argparse
import json
import os
import subprocess

from openai import OpenAI


def read_file(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return file.read()


def write_file(file_path, content):
    with open(file_path, "w", encoding="utf-8") as file:
        file.write(content)

    return f"Successfully wrote to {file_path}"


def run_bash(command):
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )

        output = result.stdout + result.stderr

        if result.returncode != 0:
            return output or f"Command failed with exit code {result.returncode}"

        return output

    except Exception as error:
        return f"Error executing command: {error}"


TOOLS = [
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
                        "description": "The path of the file to read"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "required": ["file_path", "content"],
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
                "type": "object",
                "required": ["command"],
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to execute"
                    }
                }
            }
        }
    }
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", required=True)
    args = parser.parse_args()

    client = OpenAI(
        api_key=os.environ.get("OPENROUTER_API_KEY"),
        base_url=os.environ.get("OPENROUTER_BASE_URL")
    )

    model = os.environ.get(
        "OPENROUTER_MODEL",
        "anthropic/claude-haiku-4.5"
    )

    messages = [
        {
            "role": "user",
            "content": args.p
        }
    ]

    while True:
        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS
        )

        message = chat.choices[0].message

        if not message.tool_calls:
            print(message.content or "")
            break

        messages.append(
            message.model_dump(exclude_none=True)
        )

        for tool_call in message.tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            if function_name == "Read":
                result = read_file(arguments["file_path"])

            elif function_name == "Write":
                result = write_file(
                    arguments["file_path"],
                    arguments["content"]
                )

            elif function_name == "Bash":
                result = run_bash(arguments["command"])

            else:
                result = f"Unknown tool: {function_name}"

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })


if __name__ == "__main__":
    main()
