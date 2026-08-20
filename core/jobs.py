from __future__ import annotations

import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from core.config import build_output_path

JobRunner = Callable[[str, str, str | None, Path, Callable[[int, str], None]], None]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Job:
    id: str
    mode: str
    account: str
    scene: str
    panel: str | None
    output: str
    status: str = "queued"
    progress: int = 0
    message: str = "Queued for processing"
    error: str | None = None
    created_at: str = field(default_factory=_now)
    started_at: str | None = None
    finished_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class JobStore:
    def __init__(self, runner: JobRunner, settings: Any) -> None:
        self.runner = runner
        self.settings = settings
        self._jobs: dict[str, Job] = {}
        self._lock = threading.RLock()

    def create(self, mode: str, account: str, scene: str, panel: str | None, output: str | None) -> Job:
        output_path = output or str(build_output_path(
            self.settings.output_dir if mode == "image" else self.settings.videos_dir,
            account, scene, "images" if mode == "image" else "panels",
            "triptych.png" if mode == "image" else f"{panel}.mp4",
        ))
        job = Job(str(uuid.uuid4()), mode, account, scene, panel, output_path)
        with self._lock:
            self._jobs[job.id] = job
        threading.Thread(target=self._run, args=(job,), daemon=True).start()
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self) -> list[Job]:
        with self._lock:
            return list(reversed(list(self._jobs.values())))

    def cancel(self, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job and job.status in {"queued", "running"}:
                job.status, job.message, job.finished_at = "cancelled", "Cancelled by user", _now()
            return job

    def _update(self, job: Job, progress: int, message: str) -> None:
        with self._lock:
            if job.status != "cancelled":
                job.progress, job.message = progress, message

    def _run(self, job: Job) -> None:
        with self._lock:
            if job.status == "cancelled":
                return
            job.status, job.started_at, job.message = "running", _now(), "Starting pipeline"
        try:
            self.runner(job.mode, job.account, job.scene, job.panel, Path(job.output), lambda p, m: self._update(job, p, m))
            with self._lock:
                if job.status != "cancelled":
                    job.status, job.progress, job.message, job.finished_at = "succeeded", 100, "Artifact ready", _now()
        except Exception as exc:
            with self._lock:
                if job.status != "cancelled":
                    job.status, job.message, job.error, job.finished_at = "failed", "Pipeline failed", str(exc), _now()


def pipeline_runner(pipeline: Any) -> JobRunner:
    def run(mode: str, account: str, scene: str, panel: str | None, output: Path, update: Callable[[int, str], None]) -> None:
        update(10, "Preparing prompt")
        if mode == "image":
            pipeline.run_image_generation(account, scene, output)
        else:
            if not panel:
                raise ValueError("Panel is required for video generation")
            pipeline.run_video_generation(account, scene, panel, output)
        update(95, "Saving artifact")
    return run
