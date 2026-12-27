# RepoMind v0.1: MVP Specification

## Objective
Build a local AI coding assistant that accepts a Python repository and a natural-language task, retrieves relevant code, proposes a modification, and validates the result.

## Target Users
Developers working with small Python repositories.

## Input
- Local repository path
- Natural-language coding instruction

## Core Features
1. Scan repository files while excluding irrelevant directories and sensitive files.
2. Parse Python source code using the AST module.
3. Retrieve relevant code using BM25 keyword retrieval.
4. Generate code changes using a locally hosted LLM through Ollama.
5. Present proposed changes for review before applying them.
6. Validate syntax and run available pytest tests.
7. Report modified files, test results, and errors.

## Initial Scope
- Python repositories only
- One local LLM
- Single-task code modification
- Basic code retrieval
- Manual approval of changes

## Out of Scope for v0.1
- Multi-language support
- Multi-agent collaboration
- Automated multi-step planning
- FAISS-based dense retrieval
- Automatic iterative self-repair
- IDE integration

## Technology Stack
- Python
- Ollama
- Python AST
- BM25 retrieval
- pytest
- Git for version control

## Acceptance Criteria
1. Identify relevant code for a given task.
2. Generate a proposed patch for a known bug.
3. Preserve the original code until changes are approved.
4. Apply the approved patch safely.
5. Run tests and report whether the repair succeeded.

## Initial Benchmark
The sample repository contains a deliberately incorrect discount calculation.
Baseline: 2 tests fail and 1 test passes.
Success: the proposed repair makes all three tests pass without breaking existing behavior.
