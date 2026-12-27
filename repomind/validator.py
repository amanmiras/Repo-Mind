"""Check a modified copy of a repository."""

import json
import subprocess
import sys
from pathlib import Path

from .generator import generate_repair
from .modifier import apply_edits
from .scanner import discover_files


def check_syntax(repo_path):
    """Return a list of syntax errors."""
    errors = []
    for path in discover_files(repo_path):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except (SyntaxError, ValueError) as error:
            errors.append(f"{path.name}: {error}")
    return errors


def run_tests(repo_path):
    """Run pytest. Return (passed, output)."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            cwd=repo_path, capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        return False, "Tests took longer than 60 seconds."
    return result.returncode == 0, result.stdout + result.stderr


def validate(repo_path):
    """Check syntax first, then run the tests."""
    errors = check_syntax(repo_path)
    if errors:
        return False, "\n".join(errors)
    return run_tests(repo_path)


def main():
    if len(sys.argv) < 3:
        print('Usage: py -m repomind.validator <repository_path> "<task>"')
        raise SystemExit(1)

    repository = Path(sys.argv[1])
    answer = generate_repair(repository, " ".join(sys.argv[2:]))

    try:
        edits = json.loads(answer)["edits"]
        copy, diff = apply_edits(repository, edits)
    except json.JSONDecodeError:
        print(answer)
        raise SystemExit(1)
    except (ValueError, SyntaxError, OSError) as error:
        print(f"Could not apply the edit: {error}")
        raise SystemExit(1)

    print(diff or "No changes.")
    passed, output = validate(copy)
    print(output)
    print("VALIDATION PASSED" if passed else "VALIDATION FAILED")
    print(f"Modified copy: {copy}")


if __name__ == "__main__":
    main()
