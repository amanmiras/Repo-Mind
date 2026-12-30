# RepoMind MVP

A repository-aware AI coding assistant that scans Python repositories, retrieves relevant code snippets, and proposes code repairs using a local AI model.

## Technology Stack

- Python
- Ollama
- Qwen 2.5 Coder 7B
- BM25
- Pytest

## Prerequisites

- Python 3.10+
- Ollama

## Installation

### 1. Clone the repository

    git clone https://github.com/amanmiras/Repo-Mind.git
    cd Repo-Mind

### 2. Create virtual environment

    py -m venv .venv
    .venv\Scripts\activate

### 3. Install dependencies

    py -m pip install -r requirements-dev.txt

### 4. Download the AI model

Install Ollama from https://ollama.com/download

    ollama pull qwen2.5-coder:7b

### 5. Run RepoMind

Scan repository:

    py -m repomind.scanner sample_project

Retrieve code:

    py -m repomind.retriever sample_project "calculate discount"

Generate repair:

    py -m repomind.generator sample_project "Fix discount calculation"

### 6. Run tests

    py -m pytest sample_project/tests

## Project Structure

    Repo-Mind/
    ├── docs/
    ├── repomind/
    ├── sample_project/
    ├── .gitignore
    ├── requirements.txt
    ├── requirements-dev.txt
    └── README.md

## Model

RepoMind currently uses Qwen 2.5 Coder 7B through Ollama.

The model is downloaded separately and is not included in this repository.

## Status

MVP under active development.

py -m uvicorn repomind.api:app --reload --reload-dir repomind