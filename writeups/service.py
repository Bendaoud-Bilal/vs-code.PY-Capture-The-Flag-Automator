from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from writeups.manager import WriteupManager


app = FastAPI(title="writeups", version="0.1.0")


class Settings(BaseModel):
    writeups_dir: str = "writeups"
    api_key: str = ""  # set via env in docker


def get_settings() -> Settings:
    # Simple env-based settings (kept minimal for now)
    import os

    return Settings(writeups_dir=os.getenv("WRITEUPS_DIR", "writeups"), api_key=os.getenv("WRITEUP_API_KEY", ""))


def require_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    if not settings.api_key:
        raise HTTPException(status_code=500, detail="WRITEUP_API_KEY not configured")
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


class WriteupRequest(BaseModel):
    challenge_id: int = Field(ge=1)
    title: str = Field(min_length=1)
    category: str | None = None
    url: str | None = None
    availability: dict | None = None
    steps: list[dict] | None = None
    tools_used: list[str] | None = None
    artifacts: list[dict] | None = None
    candidate_flags: list[str] | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    notes: str | None = None
    slug: str | None = None


class WriteupResponse(BaseModel):
    path: str


@app.post("/writeup", response_model=WriteupResponse, dependencies=[Depends(require_api_key)])
def create_or_update(req: WriteupRequest, settings: Settings = Depends(get_settings)) -> WriteupResponse:
    mgr = WriteupManager(settings.writeups_dir)
    res = mgr.create_or_update_writeup(
        challenge_id=req.challenge_id,
        title=req.title,
        category=req.category,
        url=req.url,
        availability=req.availability,
        steps=req.steps,
        tools_used=req.tools_used,
        artifacts=req.artifacts,
        candidate_flags=req.candidate_flags,
        confidence=req.confidence,
        notes=req.notes,
        slug=req.slug,
    )
    return WriteupResponse(path=str(Path(res.path).as_posix()))


class CommitRequest(BaseModel):
    message: str = Field(default="Update writeup")


@app.post("/writeup/commit", dependencies=[Depends(require_api_key)])
def commit_writeups(req: CommitRequest, settings: Settings = Depends(get_settings)):
    # Minimal implementation: commit all changes under writeups dir.
    # This assumes the repo is a git working tree.
    try:
        subprocess.run(["git", "add", settings.writeups_dir], check=True, capture_output=True, text=True)
        subprocess.run(["git", "commit", "-m", req.message], check=True, capture_output=True, text=True)
        return {"ok": True}
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=400, detail=(e.stderr or e.stdout or str(e)).strip())
