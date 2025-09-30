import os
import sys
import shutil
import uuid
import json
import logging
from pathlib import Path
import subprocess
from typing import Optional, List, Dict, Any

# Add parent directory to Python path so autodemo module can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

from fastapi import FastAPI, File, UploadFile, Form, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
import io
import base64

from autodemo.analyze import analyze_video_with_gemini
from autodemo.voiceover import synthesize_voiceover
from autodemo.compose import (
    compose_with_srt,
    compose_with_srt_plus,
    prepend_intro,
    chapterized_align_video_to_audio,
    create_chapterized_audio,
    _write_audio_srt,
    write_srt_for_chapterized_audio,
    _split_narration,
)


BASE_DIR = Path(__file__).resolve().parent.parent
WORK_DIR = BASE_DIR / "jobs"
WORK_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="AutoDemo Web")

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
    optimization_mode: str = "normal",  # Keep parameter for backward compatibility
    tts_model: str = "gemini-2.5-flash-preview-tts",
    api_key: Optional[str] = None
) -> None:
    logger.info(f"Starting job processing for {job_id} with voice={voice}, model={model}, tts_model={tts_model}")
    
    # Set API key in environment if provided
    original_api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key
        logger.info("Using user-provided Gemini API key")
    raw_path = job_dir / "input.mp4"
    try:
        # Use standard sequential processing
        _write_status(job_dir, "Analyzing Video", 15)
        logger.info("Starting video analysis with Gemini...")
        steps_json, narration = analyze_video_with_gemini(raw_path, job_dir, model_name=model)
        logger.info(f"Analysis complete. Narration length: {len(narration)} characters")
        (job_dir / "steps.json").write_text(json.dumps(steps_json, indent=2))
        (job_dir / "narration.txt").write_text(narration)

        _write_status(job_dir, "Generating Narration", 35)
        audio_path = job_dir / "narration.wav"
        # Ensure narration is split to match timeline length if needed
        num_timeline_steps = len(steps_json.get("timeline", []))
        narration = _split_narration(narration, num_timeline_steps)
        narration_durations = create_chapterized_audio(narration, audio_path, voice=voice, tts_model=tts_model)

        _write_status(job_dir, "Adding Intro", 45)
        intro_ms = 3000
        detected = steps_json.get("product_name")
        product_name = title or detected or os.environ.get("AUTODEMO_PRODUCT_NAME", "AutoDemo")
        intro_concat = job_dir / "with_intro.mp4"
        
        # Get logo path and color if available
        logo_path = None
        logo_color = None
        if "logo_path" in steps_json:
            logo_path = Path(steps_json["logo_path"])
            if not logo_path.exists():
                logo_path = None
                logger.warning(f"Logo file not found: {steps_json['logo_path']}")
            else:
                # Get logo color if available
                logo_color = steps_json.get("logo_color")
                if logo_color:
                    logger.info(f"Using adaptive background color: {logo_color}")
        
        prepend_intro(
            product_name,
            raw_path,
            intro_concat,
            logo_path=logo_path,
            logo_color=logo_color
        )

        _write_status(job_dir, "Aligning Video to Audio", 65)
        aligned = job_dir / "aligned.mp4"
        chapterized_align_video_to_audio(
            intro_concat, steps_json, narration_durations, aligned, intro_ms=intro_ms
        )

        _write_status(job_dir, "Composing Video", 85)
        srt_path = job_dir / "captions.srt"
        chapter_dur_s = 2.0
        write_srt_for_chapterized_audio(narration, narration_durations, srt_path, intro_ms=intro_ms, chapter_dur_s=chapter_dur_s)
        out_path = job_dir / "demo.mp4"
        compose_with_srt(
            aligned,
            audio_path,
            srt_path,
            out_path,
            audio_offset_ms=intro_ms + int(chapter_dur_s * 1000),
        )

        _write_status(job_dir, "completed", 100, extra={
            "job_id": job_id,
            "video_url": f"/api/video/{job_id}",
            "steps_url": f"/jobs/{job_id}/steps.json",
            "captions_url": f"/jobs/{job_id}/captions.srt",
            "audio_url": f"/jobs/{job_id}/narration.wav",
        })
    except Exception as e:
        _write_status(job_dir, "error", 100, extra={"error": str(e)})
    finally:
        # Restore original API key if it was changed
        if api_key and original_api_key:
            os.environ["GEMINI_API_KEY"] = original_api_key
        elif api_key and not original_api_key:
            # Remove the key if there wasn't one originally
            if "GEMINI_API_KEY" in os.environ:
                del os.environ["GEMINI_API_KEY"]


@app.post("/api/upload")
async def upload(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    voice: str = Form("Kore"),
    model: str = Form("gemini-2.5-pro"),
    tts_model: str = Form("gemini-2.5-flash-preview-tts"),
    api_key: Optional[str] = Form(None),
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
    background_tasks.add_task(
        _process_job, job_id, job_dir, voice, model, title, use_ai_intro, 
        intro_style, optimization_mode, tts_model, api_key
    )
    return {"job_id": job_id, "status_url": f"/api/status/{job_id}"}


@app.get("/api/preview-voice/{voice_name}")
async def preview_voice(voice_name: str):
    """Serve pre-generated voice preview files."""
    # Convert voice name to lowercase for file lookup
    voice_file = BASE_DIR / "voices" / f"{voice_name.lower()}_preview.wav"
    
    if not voice_file.exists():
        # Fallback: try to generate on the fly if preview doesn't exist
        # This is useful for development or if generation script hasn't been run
        return JSONResponse(
            status_code=404, 
            content={
                "error": f"Voice preview not found. Please run: python generate_voice_previews.py",
                "voice": voice_name
            }
        )
    
    return FileResponse(
        str(voice_file), 
        media_type="audio/wav",
        headers={"Content-Disposition": f"inline; filename={voice_name}_preview.wav"}
    )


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


class OverlayItem(BaseModel):
    type: str  # 'text' | 'box'
    start_ms: int
    end_ms: int
    text: Optional[str] = None
    x: Optional[int] = None
    y: Optional[int] = None
    w: Optional[int] = None
    h: Optional[int] = None
    fontsize: Optional[int] = None
    color: Optional[str] = None
    thickness: Optional[int] = None
    direction: Optional[str] = None  # for 'arrow': right|left|up|down


class SegmentItem(BaseModel):
    start_ms: int
    end_ms: int


class RenderRequest(BaseModel):
    job_id: str
    captions: List[CaptionItem]
    crop_start_ms: Optional[int] = None
    crop_end_ms: Optional[int] = None
    background_color: Optional[str] = None
    canvas_width: Optional[int] = None
    canvas_height: Optional[int] = None
    overlays: Optional[List[OverlayItem]] = None
    segments: Optional[List[SegmentItem]] = None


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
        # Prepare base video input, optionally stitching segments first
        video_input = raw_path
        if req.segments:
            seg_files: List[Path] = []
            tmp_dir = job_dir / "_render_tmp"
            tmp_dir.mkdir(exist_ok=True)
            for i, seg in enumerate(req.segments):
                start_s = max(0.0, float(int(seg.start_ms)) / 1000.0)
                dur_s = max(0.001, float(int(seg.end_ms) - int(seg.start_ms)) / 1000.0)
                seg_path = tmp_dir / f"seg_{i:02d}.mp4"
                try:
                    # Re-encode each segment for safe concat
                    cmd = [
                        "ffmpeg", "-y",
                        "-ss", f"{start_s:.3f}", "-t", f"{dur_s:.3f}",
                        "-i", str(raw_path),
                        "-vf", "format=yuv420p",
                        "-r", "30",
                        "-c:v", "h264_videotoolbox", "-b:v", "5000k",
                        "-an", str(seg_path)
                    ]
                    subprocess.run(cmd, check=True)
                    seg_files.append(seg_path)
                except Exception:
                    continue
            if seg_files:
                list_path = tmp_dir / "list.txt"
                list_path.write_text("\n".join([f"file '{p}'" for p in seg_files]))
                stitched_path = job_dir / "stitched.mp4"
                try:
                    subprocess.run([
                        "ffmpeg", "-y",
                        "-f", "concat", "-safe", "0",
                        "-i", str(list_path),
                        "-c:v", "h264_videotoolbox", "-b:v", "5000k",
                        "-movflags", "+faststart",
                        "-an", str(stitched_path)
                    ], check=True)
                    video_input = stitched_path
                except Exception:
                    video_input = raw_path

        if req.background_color or req.overlays or req.canvas_width or req.canvas_height or req.segments:
            compose_with_srt_plus(
                video_input,
                audio_path,
                srt_path,
                out_path,
                crop_start_ms=req.crop_start_ms,
                crop_end_ms=req.crop_end_ms,
                audio_offset_ms=0,
                background_color=req.background_color,
                canvas_width=req.canvas_width or 1280,
                canvas_height=req.canvas_height or 720,
                overlays=[o.model_dump() for o in (req.overlays or [])],
            )
        else:
            compose_with_srt(
                video_input,
                audio_path,
                srt_path,
                out_path,
                crop_start_ms=req.crop_start_ms,
                crop_end_ms=req.crop_end_ms,
                audio_offset_ms=0,
            )
        return {"video_url": f"/jobs/{req.job_id}/demo_edited.mp4"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


def _retry_job(job_id: str, job_dir: Path) -> None:
    logger.info(f"Retrying job {job_id}")
    try:
        steps_json_path = job_dir / "steps.json"
        narration_txt_path = job_dir / "narration.txt"
        raw_path = job_dir / "input.mp4"

        if not all([steps_json_path.exists(), narration_txt_path.exists(), raw_path.exists()]):
            raise FileNotFoundError("One or more required assets for retry are missing.")

        _write_status(job_dir, "retrying", 10)
        
        steps_json = json.loads(steps_json_path.read_text())
        narration = narration_txt_path.read_text()
        
        num_timeline_steps = len(steps_json.get("timeline", []))
        narration = _split_narration(narration, num_timeline_steps)

        _write_status(job_dir, "tts", 35)
        audio_path = job_dir / "narration.wav"
        # Use default voice and tts model for retry (could be enhanced to save these with job)
        narration_durations = create_chapterized_audio(narration, audio_path, voice="Algenib", tts_model="gemini-2.5-flash-preview-tts")

        _write_status(job_dir, "intro", 45)
        intro_ms = 3000
        product_name = steps_json.get("product_name", "AutoDemo")
        intro_concat = job_dir / "with_intro.mp4"
        
        # Get logo path and color if available
        logo_path = None
        logo_color = None
        if "logo_path" in steps_json:
            logo_path = Path(steps_json["logo_path"])
            if not logo_path.exists():
                logo_path = None
            else:
                logo_color = steps_json.get("logo_color")
        
        prepend_intro(product_name, raw_path, intro_concat, logo_path=logo_path, logo_color=logo_color)

        _write_status(job_dir, "align", 65)
        aligned = job_dir / "aligned.mp4"
        chapterized_align_video_to_audio(
            intro_concat, steps_json, narration_durations, aligned, intro_ms=intro_ms
        )

        _write_status(job_dir, "compose", 85)
        srt_path = job_dir / "captions.srt"
        chapter_dur_s = 2.0
        write_srt_for_chapterized_audio(narration, narration_durations, srt_path, intro_ms=intro_ms, chapter_dur_s=chapter_dur_s)
        out_path = job_dir / "demo.mp4"
        compose_with_srt(
            aligned,
            audio_path,
            srt_path,
            out_path,
            audio_offset_ms=intro_ms + int(chapter_dur_s * 1000),
        )

        _write_status(job_dir, "completed", 100, extra={
            "job_id": job_id,
            "video_url": f"/api/video/{job_id}",
            "steps_url": f"/jobs/{job_id}/steps.json",
        })
    except Exception as e:
        logger.error(f"Error retrying job {job_id}: {e}", exc_info=True)
        _write_status(job_dir, "error", 100, extra={"error": str(e)})


@app.post("/api/retry/{job_id}")
async def retry_job(job_id: str, background_tasks: BackgroundTasks):
    job_dir = WORK_DIR / job_id
    if not job_dir.exists():
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    
    background_tasks.add_task(_retry_job, job_id, job_dir)
    return {"message": "Retrying job", "job_id": job_id}


@app.get("/api/jobs")
async def list_jobs():
    """List all jobs with their metadata."""
    jobs = []
    for job_dir in WORK_DIR.iterdir():
        if not job_dir.is_dir():
            continue
        
        job_id = job_dir.name
        status_file = job_dir / "status.json"
        steps_file = job_dir / "steps.json"
        demo_file = job_dir / "demo.mp4"
        input_file = job_dir / "input.mp4"
        
        # Get job status
        status_data = {"stage": "unknown", "progress": 0}
        if status_file.exists():
            try:
                status_data = json.loads(status_file.read_text())
            except Exception:
                pass
        
        # Get job metadata
        metadata = {}
        if steps_file.exists():
            try:
                steps_data = json.loads(steps_file.read_text())
                metadata["product_name"] = steps_data.get("product_name", "Untitled")
            except Exception:
                pass
        
        # Get file timestamps
        created_at = input_file.stat().st_mtime if input_file.exists() else 0
        updated_at = demo_file.stat().st_mtime if demo_file.exists() else created_at
        
        jobs.append({
            "job_id": job_id,
            "status": status_data.get("stage", "unknown"),
            "progress": status_data.get("progress", 0),
            "product_name": metadata.get("product_name", "Untitled"),
            "has_demo": demo_file.exists(),
            "has_input": input_file.exists(),
            "created_at": created_at,
            "updated_at": updated_at,
        })
    
    # Sort by updated_at descending (newest first)
    jobs.sort(key=lambda x: x["updated_at"], reverse=True)
    return {"jobs": jobs}


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a job and all its files."""
    job_dir = WORK_DIR / job_id
    if not job_dir.exists():
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    
    try:
        shutil.rmtree(job_dir)
        return {"message": "Job deleted successfully", "job_id": job_id}
    except Exception as e:
        logger.error(f"Error deleting job {job_id}: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"error": str(e)})


class UpdateJobRequest(BaseModel):
    product_name: Optional[str] = None


@app.patch("/api/jobs/{job_id}")
async def update_job(job_id: str, req: UpdateJobRequest):
    """Update job metadata."""
    job_dir = WORK_DIR / job_id
    if not job_dir.exists():
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    
    steps_file = job_dir / "steps.json"
    if not steps_file.exists():
        return JSONResponse(status_code=404, content={"error": "Steps file not found"})
    
    try:
        steps_data = json.loads(steps_file.read_text())
        
        if req.product_name is not None:
            steps_data["product_name"] = req.product_name
        
        steps_file.write_text(json.dumps(steps_data, indent=2))
        return {"message": "Job updated successfully", "job_id": job_id}
    except Exception as e:
        logger.error(f"Error updating job {job_id}: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"error": str(e)})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server.main:app", host="0.0.0.0", port=8000, reload=True)
