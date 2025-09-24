import os
import sys
import shutil
import uuid
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# Add parent directory to Python path so autodemo module can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, File, UploadFile, Form, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from autodemo.analyze import analyze_video_with_gemini
from autodemo.voiceover import synthesize_voiceover
from autodemo.compose import compose_video, compose_with_srt, _write_srt, prepend_intro, align_video_to_audio, _write_audio_srt


BASE_DIR = Path(__file__).resolve().parent.parent
WORK_DIR = BASE_DIR / "jobs"
WORK_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Autodemo Web")

# CORS for Next.js dev (configurable via AUTODEMO_CORS_ORIGINS, comma-separated)
origins_env = os.environ.get("AUTODEMO_CORS_ORIGINS")
if origins_env:
    origins = [o.strip() for o in origins_env.split(",") if o.strip()]
else:
    origins = ["http://localhost:3000", "http://127.0.0.1:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _status_path(job_dir: Path) -> Path:
    return job_dir / "status.json"


def _write_status(job_dir: Path, stage: str, progress: int, extra: Optional[Dict[str, Any]] = None) -> None:
    data: Dict[str, Any] = {"stage": stage, "progress": progress}
    if extra:
        data.update(extra)
    _status_path(job_dir).write_text(json.dumps(data))


@app.get("/api/status/{job_id}")
def job_status(job_id: str):
    job_dir = WORK_DIR / job_id
    p = _status_path(job_dir)
    if not p.exists():
        return JSONResponse(status_code=404, content={"error": "not found"})
    try:
        return json.loads(p.read_text())
    except Exception:
        return JSONResponse(status_code=500, content={"error": "status unreadable"})


def _process_job(
    job_id: str,
    job_dir: Path,
    voice: str,
    model: str,
    title: Optional[str],
    use_ai_intro: bool = False,
    intro_style: str = "modern",
    optimization_mode: str = "normal"  # Keep parameter for backward compatibility
) -> None:
    raw_path = job_dir / "input.mp4"
    try:
        # Use standard sequential processing
        _write_status(job_dir, "analyzing", 15)
        steps_json, narration = analyze_video_with_gemini(raw_path, job_dir, model_name=model)
        (job_dir / "steps.json").write_text(json.dumps(steps_json, indent=2))
        (job_dir / "narration.txt").write_text(narration)

        _write_status(job_dir, "tts", 35)
        audio_path = job_dir / "narration.wav"
        synthesize_voiceover(narration, audio_path, voice, use_gemini_tts=True)

        _write_status(job_dir, "intro", 45)
        intro_ms = 3000
        detected = steps_json.get("product_name")
        product_name = title or detected or os.environ.get("AUTODEMO_PRODUCT_NAME", "Autodemo")
        intro_concat = job_dir / "with_intro.mp4"
        prepend_intro(
            product_name,
            raw_path,
            intro_concat
        )

        _write_status(job_dir, "align", 65)
        aligned = job_dir / "aligned.mp4"
        align_video_to_audio(intro_concat, steps_json, audio_path, aligned, intro_ms=intro_ms)

        _write_status(job_dir, "compose", 85)
        srt_path = job_dir / "captions.srt"
        _write_audio_srt(narration, audio_path, srt_path, intro_ms=intro_ms)
        out_path = job_dir / "demo.mp4"
        compose_with_srt(aligned, audio_path, srt_path, out_path)

        _write_status(job_dir, "completed", 100, extra={
            "job_id": job_id,
            "video_url": f"/api/video/{job_id}",
            "steps_url": f"/jobs/{job_id}/steps.json",
            "captions_url": f"/jobs/{job_id}/captions.srt",
            "audio_url": f"/jobs/{job_id}/narration.wav",
        })
    except Exception as e:
        _write_status(job_dir, "error", 100, extra={"error": str(e)})


@app.post("/api/upload")
async def upload(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    voice: str = Form("Kore"),
    model: str = Form("gemini-2.5-pro"),
    title: Optional[str] = Form(None),
    use_ai_intro: bool = Form(False),
    intro_style: str = Form("modern"),
    optimization_mode: str = Form("normal")
):
    job_id = str(uuid.uuid4())
    job_dir = WORK_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    # Save uploaded file
    raw_path = job_dir / "input.mp4"
    with raw_path.open("wb") as f:
        shutil.copyfileobj(video.file, f)

    _write_status(job_dir, "received", 5, extra={"job_id": job_id})
    background_tasks.add_task(_process_job, job_id, job_dir, voice, model, title, use_ai_intro, intro_style, optimization_mode)
    return {"job_id": job_id, "status_url": f"/api/status/{job_id}"}


@app.get("/api/video/{job_id}")
def get_video(job_id: str):
    path = WORK_DIR / job_id / "demo.mp4"
    if not path.exists():
        return JSONResponse(status_code=404, content={"error": "Not found"})
    return FileResponse(str(path), media_type="video/mp4")


app.mount("/jobs", StaticFiles(directory=str(WORK_DIR)), name="jobs")


class CaptionItem(BaseModel):
    name: str
    start_ms: int
    end_ms: int


class RenderRequest(BaseModel):
    job_id: str
    captions: List[CaptionItem]
    crop_start_ms: Optional[int] = None
    crop_end_ms: Optional[int] = None


@app.post("/api/render")
def render(req: RenderRequest):
    job_dir = WORK_DIR / req.job_id
    if not job_dir.exists():
        return JSONResponse(status_code=404, content={"error": "job not found"})

    raw_path = job_dir / "input.mp4"
    audio_path = job_dir / "narration.aiff"
    if not audio_path.exists():
        # Attempt to synthesize from narration.txt if missing
        nar_path = job_dir / "narration.txt"
        if nar_path.exists():
            try:
                synthesize_voiceover(nar_path.read_text(), audio_path, voice="Samantha")
            except Exception:
                pass

    # Write custom SRT from provided captions
    srt_path = job_dir / "edited.srt"
    lines = []
    for i, item in enumerate(req.captions, start=1):
        def fmt(ms: int) -> str:
            h = ms // 3600000
            m = (ms % 3600000) // 60000
            s = (ms % 60000) // 1000
            msr = ms % 1000
            return f"{h:02}:{m:02}:{s:02},{msr:03}"
        lines.append(str(i))
        lines.append(f"{fmt(item.start_ms)} --> {fmt(item.end_ms)}")
        lines.append(item.name)
        lines.append("")
    srt_path.write_text("\n".join(lines))

    out_path = job_dir / "demo_edited.mp4"
    try:
        compose_with_srt(
            raw_path,
            audio_path,
            srt_path,
            out_path,
            crop_start_ms=req.crop_start_ms,
            crop_end_ms=req.crop_end_ms,
        )
        return {"video_url": f"/jobs/{req.job_id}/demo_edited.mp4"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server.main:app", host="0.0.0.0", port=8000, reload=True)
