"""Try a fix, test it, and retry with the error if it fails."""

import json
import sys
from pathlib import Path

from .generator import generate_repair
from .modifier import apply_edits
from .validator import validate

MAX_ATTEMPTS = 3


def is_test_file(name):
    path = Path(name)
    return "tests" in path.parts or path.name.startswith("test_")


def show_result(reply, copy, summary):
    """Print the fix in plain language."""
    # The model sometimes writes the key with a capital E.
    explanation = reply.get("explanation") or reply.get("Explanation")
    print("\nWHAT WAS WRONG")
    print(explanation or "No explanation given.")

    for edit in reply["edits"]:
        print(f"\nCORRECTED CODE ({edit['file']}, {edit['name']})\n")
        print(edit["new_code"])

    print(f"\nTEST RESULT: {summary}")
    print(f"\nThe corrected copy is saved in:\n{copy}")
    print("Your original files were not changed.")


def repair(repo_path, task):
    """Return True if a fix passes validation."""
    prompt = task

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"Working on a fix (attempt {attempt} of {MAX_ATTEMPTS})...")
        answer = generate_repair(repo_path, prompt)

        try:
            reply = json.loads(answer)
            edits = reply["edits"]
            # The model must fix the code, not change the tests.
            if any(is_test_file(edit["file"]) for edit in edits):
                raise ValueError("Test files must not be edited.")
            copy, diff = apply_edits(repo_path, edits)
        except json.JSONDecodeError:
            print(answer)
            error = answer
        except (ValueError, SyntaxError, OSError) as problem:
            print(f"Could not apply the edit: {problem}")
            error = str(problem)
        else:
            passed, output = validate(copy)
            lines = output.strip().splitlines()
            summary = lines[-1] if lines else "No output."
            if passed:
                show_result(reply, copy, summary)
                return True
            print(f"That fix did not pass the tests: {summary}")
            error = f"{diff}\n{output}"

        # Give the model the latest error on the next attempt.
        prompt = (
            f"{task}\n\nYour previous attempt failed:\n{error[-1500:]}\n"
            "Give a corrected fix."
        )

    print("\nNo passing fix found. The original project was not changed.")
    return False


def main():
    if len(sys.argv) < 3:
        print('Usage: py -m repomind.agent <repository_path> "<task>"')
        raise SystemExit(1)

    passed = repair(sys.argv[1], " ".join(sys.argv[2:]))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
