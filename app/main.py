from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.config import DEFAULT_SETTINGS
from core.jobs import JobStore, pipeline_runner
from core.pipeline import GeminiPipeline

app = FastAPI(title="Gemini Automation API", version="2.0.0")
pipeline = GeminiPipeline(settings=DEFAULT_SETTINGS)
jobs = JobStore(pipeline_runner(pipeline), DEFAULT_SETTINGS)
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")


class JobRequest(BaseModel):
    mode: Literal["image", "video"]
    account: str = Field(default="akun1", min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    scene: str = Field(default="scene_1", min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_-]+$")
    panel: str | None = Field(default="center", max_length=32)
    output: str | None = Field(default=None, max_length=500)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((FRONTEND_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "gemini-automation", "version": "2.0.0"}


@app.post("/api/jobs", status_code=202)
def create_job(request: JobRequest) -> dict:
    if request.mode == "video" and request.panel not in {"left", "center", "right"}:
        raise HTTPException(status_code=422, detail="Panel must be left, center, or right")
    if request.account not in DEFAULT_SETTINGS.accounts:
        raise HTTPException(status_code=422, detail=f"Unknown account: {request.account}")
    return {"job": jobs.create(request.mode, request.account, request.scene, request.panel, request.output).to_dict()}


@app.get("/api/jobs")
def list_jobs() -> dict:
    return {"jobs": [job.to_dict() for job in jobs.list()]}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job.to_dict()}


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    job = jobs.cancel(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job.to_dict()}


@app.get("/preview/{path:path}")
def preview_file(path: str) -> FileResponse:
    candidate = (BASE_DIR / path).resolve()
    if BASE_DIR not in candidate.parents or not candidate.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(candidate)
