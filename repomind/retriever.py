
import ast
import re
import sys
from pathlib import Path

from rank_bm25 import BM25Okapi

from .scanner import discover_files


def extract_chunks(file_path, repo_path):
    """Extract searchable function and class chunks from a Python file."""
    try:
        source = file_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(file_path))
    except (SyntaxError, UnicodeDecodeError, OSError) as error:
        print(f"Skipping {file_path}: {error}", file=sys.stderr)
        return []

    lines = source.splitlines()
    relative_path = file_path.relative_to(repo_path)
    chunks = []

    for node in ast.walk(tree):
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            start = node.lineno - 1
            end = node.end_lineno

            code = "\n".join(lines[start:end])

            chunks.append({
                "file": str(relative_path),
                "name": node.name,
                "type": (
                    "class"
                    if isinstance(node, ast.ClassDef)
                    else "function"
                ),
                "code": code,
                "text": f"{relative_path} {node.name} {code}",
            })

    return chunks



def tokenize(text):
    """Split text into words and separate identifier components."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    text = text.replace("_", " ")
    return re.findall(r"[a-zA-Z0-9]+", text.lower())



def retrieve_code(repo_path, query, top_k=5):
    """Return the most relevant code chunks for a query."""
    repo_path = Path(repo_path).resolve()
    files = discover_files(repo_path)

    chunks = []

    for file_path in files:
        chunks.extend(extract_chunks(file_path, repo_path))

    if not chunks:
        return []

    tokenized_chunks = [
        tokenize(chunk["text"]) for chunk in chunks
    ]

    retriever = BM25Okapi(tokenized_chunks)
    query_tokens = tokenize(query)
    scores = retriever.get_scores(query_tokens)

    ranked_indices = sorted(
        range(len(chunks)),
        key=lambda index: scores[index],
        reverse=True,
    )

    results = []

    for index in ranked_indices[:top_k]:
        result = chunks[index].copy()
        result["score"] = round(float(scores[index]), 4)
        results.append(result)

    return results


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(
            'Usage: py -m repomind.retriever '
            '<repository_path> "<task description>"'
        )
        raise SystemExit(1)

    repository = sys.argv[1]
    task = " ".join(sys.argv[2:])

    results = retrieve_code(repository, task)

    print(f"\nTask: {task}")
    print(f"Retrieved chunks: {len(results)}")

    for result in results:
        print(
            f"\n--- {result['file']} | "
            f"{result['type']}: {result['name']} | "
            f"score: {result['score']} ---"
        )
        print(result["code"])
