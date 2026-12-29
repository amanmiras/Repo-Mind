"""Web backend for RepoMind."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .agent import repair

app = FastAPI(title="RepoMind")


class RepairRequest(BaseModel):
    repo_path: str
    task: str


@app.post("/repair")
def run_repair(request: RepairRequest):
    if not request.repo_path.strip() or not request.task.strip():
        raise HTTPException(400, "Project path and task are required.")
    try:
        return repair(request.repo_path, request.task)
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error))
