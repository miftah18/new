from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pathlib import Path

from core.pipeline import GeminiPipeline
from core.config import DEFAULT_SETTINGS, build_output_path

app = FastAPI(title="Gemini Automation API", version="1.0.0")
pipeline = GeminiPipeline(settings=DEFAULT_SETTINGS)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")


class GenerateImageRequest(BaseModel):
    account: str = "akun1"
    scene: str = "scene_1"
    output: str | None = None


class GenerateVideoRequest(BaseModel):
    account: str = "akun1"
    scene: str = "scene_1"
    panel: str = "center"
    output: str | None = None


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_path = FRONTEND_DIR / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/preview/{path:path}")
def preview_file(path: str) -> FileResponse:
    file_path = BASE_DIR / path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)


@app.post("/image/generate")
def generate_image(request: GenerateImageRequest) -> dict[str, str]:
    try:
        output_path = request.output or str(build_output_path(
            pipeline.settings.output_dir,
            request.account,
            request.scene,
            "images",
            "triptych.png",
        ))
        pipeline.run_image_generation(request.account, request.scene, output_path)
        return {"status": "success", "output": output_path}
    except Exception as exc:  # pragma: no cover - runtime path
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/video/generate")
def generate_video(request: GenerateVideoRequest) -> dict[str, str]:
    try:
        output_path = request.output or str(build_output_path(
            pipeline.settings.videos_dir,
            request.account,
            request.scene,
            "panels",
            f"{request.panel}.mp4",
        ))
        pipeline.run_video_generation(request.account, request.scene, request.panel, output_path)
        return {"status": "success", "output": output_path}
    except Exception as exc:  # pragma: no cover - runtime path
        raise HTTPException(status_code=500, detail=str(exc)) from exc
