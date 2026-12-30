"""Try a fix, test it, and retry with the error if it fails."""

import json
import sys
from pathlib import Path

from .applier import file_hash
from .generator import generate_repair
from .modifier import apply_edits
from .validator import check_syntax, validate

MAX_ATTEMPTS = 3


def is_test_file(name):
    path = Path(name)
    return "tests" in path.parts or path.name.startswith("test_")


def find_errors(repo_path):
    """Run the checks on a copy and turn the failures into a task."""
    copy, _ = apply_edits(repo_path, [])  # no edits: just a safe copy

    errors = check_syntax(copy)
    if errors:
        raise ValueError(f"Syntax errors cannot be fixed yet: {errors[0]}")

    passed, output = validate(copy)
    if passed:
        raise ValueError("All tests pass. Describe the change you want.")
    if "no tests ran" in output:
        raise ValueError("No tests found. Describe the change you want.")

    return f"Fix the code so these failing tests pass:\n{output[-1500:]}"


def repair(repo_path, task):
    """Return a dictionary describing what happened."""
    if not task.strip():
        task = find_errors(repo_path)

    prompt = task
    log = []

    for attempt in range(1, MAX_ATTEMPTS + 1):
        answer = generate_repair(repo_path, prompt)

        try:
            reply = json.loads(answer)
            edits = reply["edits"]
            # The model must fix the code, not change the tests.
            if any(is_test_file(edit["file"]) for edit in edits):
                raise ValueError("Test files must not be edited.")
            copy, diff = apply_edits(repo_path, edits)
            # Remember how the original files looked, for the apply step.
            originals = {
                edit["file"]: file_hash(Path(repo_path) / edit["file"])
                for edit in edits
            }
        except json.JSONDecodeError:
            error = answer
            log.append(f"Attempt {attempt}: {answer}")
        except (ValueError, SyntaxError, OSError) as problem:
            error = str(problem)
            log.append(f"Attempt {attempt}: could not apply the edit: {error}")
        else:
            passed, output = validate(copy)
            lines = output.strip().splitlines()
            summary = lines[-1] if lines else "No output."
            log.append(f"Attempt {attempt}: {summary}")
            if passed:
                return {
                    "success": True,
                    # The model sometimes writes the key with a capital E.
                    "explanation": reply.get("explanation")
                    or reply.get("Explanation")
                    or "No explanation given.",
                    "edits": edits,
                    "diff": diff,
                    "summary": summary,
                    "copy_path": str(copy),
                    "originals": originals,
                    "log": log,
                }
            error = f"{diff}\n{output}"

        # Give the model the latest error on the next attempt.
        prompt = (
            f"{task}\n\nYour previous attempt failed:\n{error[-1500:]}\n"
            "Give a corrected fix."
        )

    return {"success": False, "log": log}


def show_result(result):
    """Print the result in plain language."""
    if not result["success"]:
        print("No passing fix found.")
        print("\n".join(result["log"]))
    else:
        print("\nWHAT WAS WRONG")
        print(result["explanation"])
        for edit in result["edits"]:
            print(f"\nCORRECTED CODE ({edit['file']}, {edit['name']})\n")
            print(edit["new_code"])
        print(f"\nTEST RESULT: {result['summary']}")
        print(f"\nThe corrected copy is saved in:\n{result['copy_path']}")
    print("Your original files were not changed.")


def main():
    if len(sys.argv) < 2:
        print('Usage: py -m repomind.agent <repository_path> ["<task>"]')
        raise SystemExit(1)

    print("Working on a fix...")
    try:
        result = repair(sys.argv[1], " ".join(sys.argv[2:]))
    except (ValueError, OSError) as error:
        print(error)
        raise SystemExit(1)
    show_result(result)
    raise SystemExit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
