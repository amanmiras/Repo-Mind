"""Web backend for RepoMind."""

import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .agent import repair
from .applier import apply_fix

app = FastAPI(title="RepoMind")

# Tested fixes waiting for approval. Cleared when the server restarts.
pending = {}


class RepairRequest(BaseModel):
    repo_path: str
    task: str


@app.post("/repair")
def run_repair(request: RepairRequest):
    if not request.repo_path.strip() or not request.task.strip():
        raise HTTPException(400, "Project path and task are required.")
    try:
        result = repair(request.repo_path, request.task)
        if result["success"]:
            run_id = uuid.uuid4().hex
            repo = Path(request.repo_path).resolve()
            pending[run_id] = (repo, result["copy_path"], result["originals"])
            result["run_id"] = run_id
        return result
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error))


class ApplyRequest(BaseModel):
    run_id: str


@app.post("/apply")
def apply_run(request: ApplyRequest):
    # The page sends only an ID, so it cannot choose which files to overwrite.
    if request.run_id not in pending:
        raise HTTPException(404, "This fix is no longer available. Run again.")
    try:
        backup = apply_fix(*pending[request.run_id])
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error))
    del pending[request.run_id]
    return {"backup_path": backup}
