
import argparse
import json
import os
import subprocess
from pathlib import Path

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


def load_skills():
    skills_dir = Path(".claude/skills")
    skills = []

    if not skills_dir.exists():
        return skills

    for skill_file in skills_dir.glob("*/SKILL.md"):
        content = skill_file.read_text(encoding="utf-8")

        if not content.startswith("---"):
            continue

        parts = content.split("---", 2)

        if len(parts) < 3:
            continue

        metadata = parts[1]
        name = skill_file.parent.name
        description = ""

        for line in metadata.splitlines():
            if line.strip().startswith("name:"):
                name = line.split(":", 1)[1].strip()
            elif line.strip().startswith("description:"):
                description = line.split(":", 1)[1].strip()

        skills.append({
            "name": name,
            "description": description,
            "body": parts[2].strip()
        })

    return skills


def resolve_slash_command(prompt, skills):
    if not prompt.startswith("/"):
        return None, prompt

    command = prompt[1:].split()[0] if prompt[1:].split() else ""

    for skill in skills:
        if skill["name"] == command:
            return skill, skill["body"]

    return None, prompt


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

    # Discover skill names and descriptions.
    skills = load_skills()

    # Resolve a slash command, if one was provided.
    invoked_skill, user_prompt = resolve_slash_command(
        args.p,
        skills
    )

    # Build the system message containing skill descriptions only.
    system_content = "You have access to the following skills:\n\n"

    for skill in skills:
        system_content += (
            f"- {skill['name']}: {skill['description']}\n"
        )

    messages = [
        {
            "role": "system",
            "content": system_content.strip()
        },
        {
            "role": "user",
            "content": user_prompt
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
