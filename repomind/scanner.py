
import ast
import sys
from pathlib import Path

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "build",
    "dist",
}

EXCLUDED_FILES = {
    ".env",
}

SOURCE_EXTENSIONS = {".py"}


def discover_files(repo_path):
    """Find supported source files in a repository."""
    repo_path = Path(repo_path).resolve()

    if not repo_path.is_dir():
        raise ValueError(f"Not a valid directory: {repo_path}")

    files = []

    for path in repo_path.rglob("*"):
        if not path.is_file():
            continue

        relative_path = path.relative_to(repo_path)

        if any(part in EXCLUDED_DIRS for part in relative_path.parts):
            continue

        if path.name in EXCLUDED_FILES:
            continue

        if path.suffix in SOURCE_EXTENSIONS:
            files.append(path)

    return sorted(files)


def analyze_file(file_path):
    """Extract functions, classes and imports from a Python file."""
    try:
        source = file_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(file_path))
    except (SyntaxError, UnicodeDecodeError, OSError) as error:
        return {"error": str(error)}

    functions = []
    classes = []
    imports = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)

        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)

        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.append(module)

    return {
        "functions": sorted(set(functions)),
        "classes": sorted(set(classes)),
        "imports": sorted(set(imports)),
    }


def scan_repository(repo_path):
    """Discover files and analyze each Python file."""
    repo_path = Path(repo_path).resolve()
    files = discover_files(repo_path)

    print(f"Repository: {repo_path}")
    print(f"Python files found: {len(files)}")

    for file_path in files:
        relative_path = file_path.relative_to(repo_path)
        result = analyze_file(file_path)

        print(f"\n--- {relative_path} ---")

        if "error" in result:
            print(f"Analysis error: {result['error']}")
            continue

        print(f"Functions: {result['functions']}")
        print(f"Classes:   {result['classes']}")
        print(f"Imports:   {result['imports']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: py scanner.py <repository_path>")
        raise SystemExit(1)

    try:
        scan_repository(sys.argv[1])
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        raise SystemExit(1)
