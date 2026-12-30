
import json
import sys
from urllib.error import HTTPError, URLError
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
3. Reply with only a JSON object in this form:
{"Explanation": "...", "edits": [{"file": "...", "name": "...", "new_code": "..."}]}
4. "file" and "name" must match the retrieved context. "new_code" is the complete corrected function.
5. Do not claim that tests passed unless they were actually run.
6. If the context is insufficient, state what additional code is needed.
7. Do not modify files yourself. Only propose a repair.
8. Keep all existing comments and docstrings unless they are wrong.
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
        "format": "json",
        "options": {
            "temperature": 0,
            "num_ctx": 8192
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

            reply = json.loads(result["message"]["content"])
            known = {(c["file"], c["name"]) for c in chunks}

        if not isinstance(reply, dict) or not reply.get("edits"):
            return "The model proposed no edits."

        for edit in reply["edits"]:
            if (not isinstance(edit, dict)
                    or (edit.get("file"), edit.get("name")) not in known
                    or not isinstance(edit.get("new_code"), str)):
                return f"Rejected invalid edit: {edit}"

        return json.dumps(reply, indent=2)

    except HTTPError as error:
        return f"Ollama returned an error: {error}. Is the model downloaded?"

    except TimeoutError:
        return "The model took too long to reply. Try again."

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
