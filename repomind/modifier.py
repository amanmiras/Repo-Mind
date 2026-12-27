"""Apply proposed edits to a temporary copy of a repository."""

import ast
import difflib
import json
import shutil
import sys
import tempfile
import textwrap
from pathlib import Path

from .scanner import EXCLUDED_DIRS, EXCLUDED_FILES

DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def replace_definition(source, name, new_code):
    """Return source with the named function or class replaced."""
    matches = [
        node for node in ast.walk(ast.parse(source))
        if isinstance(node, DEFINITIONS) and node.name == name
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one '{name}', found {len(matches)}")
    node = matches[0]

    new_code = textwrap.dedent(new_code).strip("\n")
    body = ast.parse(new_code).body
    if (len(body) != 1 or not isinstance(body[0], DEFINITIONS)
            or body[0].name != name):
        raise ValueError(f"New code must contain only '{name}'")

    start = node.lineno
    # Keep existing decorators unless the new code supplies its own.
    if body[0].decorator_list and node.decorator_list:
        start = min(d.lineno for d in node.decorator_list)

    lines = source.split("\n")
    indent = " " * node.col_offset
    lines[start - 1:node.end_lineno] = textwrap.indent(new_code, indent).split("\n")
    result = "\n".join(lines)
    ast.parse(result)  # the whole file must still be valid Python
    return result


def apply_edits(repo_path, edits):
    """Apply edits to a copy. Return (copy_path, diff_text)."""
    repo = Path(repo_path).resolve()
    copy = (Path(tempfile.mkdtemp(prefix="repomind_")) / repo.name).resolve()
    shutil.copytree(
        repo, copy,
        ignore=shutil.ignore_patterns(*EXCLUDED_DIRS, *EXCLUDED_FILES),
    )

    originals = {}
    for edit in edits:
        target = (copy / edit["file"]).resolve()
        if not target.is_relative_to(copy) or not target.is_file():
            raise ValueError(f"Invalid file path: {edit['file']}")

        with open(target, encoding="utf-8", newline="") as handle:
            raw = handle.read()
        newline = "\r\n" if "\r\n" in raw else "\n"
        source = raw.replace("\r\n", "\n")
        originals.setdefault(target, source)

        updated = replace_definition(source, edit["name"], edit["new_code"])
        if source.endswith("\n") and not updated.endswith("\n"):
            updated += "\n"
        with open(target, "w", encoding="utf-8", newline=newline) as handle:
            handle.write(updated)

    diff = []
    for target, before in originals.items():
        name = target.relative_to(copy).as_posix()
        after = target.read_text(encoding="utf-8")
        diff.extend(difflib.unified_diff(
            before.splitlines(), after.splitlines(),
            f"a/{name}", f"b/{name}", lineterm="",
        ))

    return copy, "\n".join(diff)


def main():
    from .generator import generate_repair

    if len(sys.argv) < 3:
        print('Usage: py -m repomind.modifier <repository_path> "<task>"')
        raise SystemExit(1)

    repository = sys.argv[1]
    answer = generate_repair(repository, " ".join(sys.argv[2:]))

    try:
        reply = json.loads(answer)
    except json.JSONDecodeError:
        print(answer)  # an error or "no edits" message from the generator
        raise SystemExit(1)

    try:
        copy, diff = apply_edits(repository, reply["edits"])
    except (ValueError, SyntaxError, OSError) as error:
        print(f"Could not apply the edit: {error}")
        raise SystemExit(1)

    print(diff or "No changes.")
    print(f"\nModified copy: {copy}")
    print("The original project was not changed.")


if __name__ == "__main__":
    main()
