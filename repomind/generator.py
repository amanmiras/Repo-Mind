
import json
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

from .retriever import retrieve_code

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5-coder:7b"


def generate_repair(repo_path, task, top_k=5):
    """Retrieve relevant code and ask the local model for a repair."""

    chunks = retrieve_code(repo_path, task, top_k=top_k)

    if not chunks:
        return "No code chunks were found in the repository."

    context_parts = []

    for chunk in chunks:
        context_parts.append(
            f"File: {chunk['file']}\n"
            f"Name: {chunk['name']}\n"
            f"Type: {chunk['type']}\n"
            f"Code:\n{chunk['code']}"
        )

    context = "\n\n".join(context_parts)

    system_prompt = """
You are RepoMind, a repository-aware coding assistant.

Use the supplied repository context to solve the user's task.

Rules:
1. Base your analysis on the provided source code.
2. Identify the file and function that need changing.
3. Explain the bug or required change.
4. Provide the complete corrected function or a unified diff.
5. Do not claim that tests passed unless they were actually run.
6. If the context is insufficient, state what additional code is needed.
7. Do not modify files yourself. Only propose a repair.
"""

    user_prompt = f"""
Task:
{task}

Retrieved repository context:
{context}

Analyze the task and propose the smallest correct repair.
"""

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {
            "temperature": 0
        },
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["message"]["content"]

    except URLError as error:
        return (
            f"Could not connect to Ollama at {OLLAMA_URL}.\n"
            f"Check that Ollama is running. Details: {error}"
        )

    except (KeyError, json.JSONDecodeError) as error:
        return f"Could not interpret the Ollama response: {error}"


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(
            'Usage: py -m repomind.generator '
            '<repository_path> "<task description>"'
        )
        raise SystemExit(1)

    repository = sys.argv[1]
    task = " ".join(sys.argv[2:])

    print("Retrieving code and asking the local model...\n")

    answer = generate_repair(repository, task)

    print("=" * 60)
    print("REPOMIND PROPOSED REPAIR")
    print("=" * 60)
    print(answer)
