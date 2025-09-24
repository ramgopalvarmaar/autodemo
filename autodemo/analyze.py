import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

from .gemini import summarize_frames_with_gemini, detect_brand_from_frames


def _ffprobe_duration_seconds(video_path: Path) -> Optional[float]:
    # First try: simple format duration
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nk=1:nw=1",
            str(video_path),
        ]
        out = subprocess.check_output(cmd).decode("utf-8").strip()
        if out and out.upper() != "N/A":
            return float(out)
    except Exception:
        pass

    # Second try: inspect video stream JSON
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-count_frames",
            "-show_entries",
            "stream=nb_read_frames,avg_frame_rate,duration",
            "-of",
            "json",
            str(video_path),
        ]
        out = subprocess.check_output(cmd).decode("utf-8")
        info = json.loads(out)
        streams = info.get("streams", [])
        if streams:
            st = streams[0]
            dur = st.get("duration")
            if isinstance(dur, str) and dur.upper() != "N/A":
                return float(dur)
            # Compute from frames and fps
            nb = st.get("nb_read_frames") or st.get("nb_frames")
            fps_str = st.get("avg_frame_rate") or "0/1"
            if isinstance(nb, str) and nb.isdigit():
                num, den = fps_str.split("/")
                try:
                    fps = float(num) / float(den)
                    if fps > 0:
                        return int(nb) / fps
                except Exception:
                    pass
    except Exception:
        pass

    # Last resort: parse stderr of ffmpeg -i for Duration: HH:MM:SS.xx
    try:
        proc = subprocess.run(["ffmpeg", "-i", str(video_path)], capture_output=True, text=True)
        err = proc.stderr or ""
        import re
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", err)
        if m:
            h = float(m.group(1)); mnt = float(m.group(2)); s = float(m.group(3))
            return h * 3600 + mnt * 60 + s
    except Exception:
        pass

    return None


def _extract_frames(video_path: Path, frames_dir: Path, fps: float = 1.0) -> List[Path]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    pattern = frames_dir / "frame_%04d.jpg"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps}",
        str(pattern),
    ]
    subprocess.run(cmd, check=True)
    return sorted(frames_dir.glob("frame_*.jpg"))


def _fallback_summary(duration: float) -> Tuple[Dict[str, Any], str]:
    # Build a simple, professional timeline and narration without AI
    # Choose 3-5 steps based on duration
    candidate_names = [
        "Overview",
        "Navigate the Interface",
        "Perform an Action",
        "Review the Outcome",
        "Wrap Up",
    ]
    num_steps = 4 if duration >= 12 else 3
    segment = duration / num_steps
    timeline = []
    for i in range(num_steps):
        start_ms = int(i * segment * 1000)
        end_ms = int(min(duration, (i + 1) * segment) * 1000)
        timeline.append({
            "name": candidate_names[i],
            "action": "scene",
            "start_ms": start_ms,
            "end_ms": end_ms,
        })
    narration = (
        "In this short demo, I’ll walk you through the key steps of the experience. "
        "We begin with an overview to establish context, then move naturally through the main interface. "
        "Next, we perform a representative action so you can see how inputs and controls work together. "
        "After that, we review the outcome and highlight what’s most important to notice on the screen. "
        "By the end, you’ll have a clear sense of the flow and how to repeat it on your own."
    )
    return {"timeline": timeline}, narration


def analyze_video_with_gemini(video_path: Path, out_dir: Path, fps: float = 1.0, model_name: str = "gemini-2.5-flash") -> Tuple[Dict[str, Any], str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    duration = _ffprobe_duration_seconds(video_path)
    frames = _extract_frames(video_path, out_dir / "frames", fps=fps)
    if duration is None:
        # Approximate duration from sampled frames
        if len(frames) > 1:
            duration = max(2.0, (len(frames) - 1) / float(fps))
        elif len(frames) == 1:
            duration = 2.0
        else:
            duration = 8.0
    try:
        # Brand detection (best-effort; ignore errors)
        try:
            brand = detect_brand_from_frames(frames, model_name=model_name)
        except Exception:
            brand = {"product_name": "", "logo_text": "", "logo_bbox": None}

        brand_name = brand.get("product_name", "") if isinstance(brand, dict) else ""
        summary = summarize_frames_with_gemini(frames, duration_s=duration, model_name=model_name, brand_hint=brand_name)
        timeline = summary.get("timeline", [])
        narration = summary.get("narration", "")
        if not timeline or not narration:
            fallback, narration = _fallback_summary(duration)
            timeline = fallback["timeline"]
        # Attach detected product name for downstream intro rendering
        if brand.get("product_name"):
            summary["product_name"] = brand.get("product_name")
    except Exception:
        fallback, narration = _fallback_summary(duration)
        timeline = fallback["timeline"]

    steps_json = {
        "title": "Screen Recording Demo",
        "viewport": {"width": 1280, "height": 720},
        "timeline": timeline,
    }
    if 'brand' in locals() and brand.get("product_name"):
        steps_json["product_name"] = brand.get("product_name")
    return steps_json, narration


