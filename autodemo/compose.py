import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


def _write_srt(steps: Dict[str, Any], srt_path: Path) -> None:
    # Simple captions derived from timeline
    lines = []
    for i, item in enumerate(steps.get("timeline", []), start=1):
        start_ms = int(item.get("start_ms", 0))
        end_ms = int(item.get("end_ms", start_ms + 1000))
        def fmt(ms: int) -> str:
            h = ms // 3600000
            m = (ms % 3600000) // 60000
            s = (ms % 60000) // 1000
            msr = ms % 1000
            return f"{h:02}:{m:02}:{s:02},{msr:03}"

        text = item.get("name", item.get("action", "Step"))
        lines.append(str(i))
        lines.append(f"{fmt(start_ms)} --> {fmt(end_ms)}")
        lines.append(text)
        lines.append("")
    srt_path.write_text("\n".join(lines))


def compose_video(video_path: Path, audio_path: Path, out_video_path: Path, steps: Dict[str, Any], captions_path: Optional[Path] = None) -> None:
    temp_srt = captions_path or out_video_path.with_suffix('.srt')
    _write_srt(steps, temp_srt)

    # Modern subtitle styling with professional appearance
    srt_escaped = str(temp_srt).replace("'", "\\'")
    subtitle_filter = (
        f"subtitles=filename='{srt_escaped}':"
        f"{_subtitle_style()}"
    )
    # Downscale to speed up encoding. Override with AUTODEMO_SCALE_H (e.g., 720 or 480)
    target_h = int(os.environ.get("AUTODEMO_SCALE_H", "720"))
    vf_chain = f"scale=-2:{target_h},{subtitle_filter},format=yuv420p"

    # Try hardware-accelerated encode first (macOS), fall back to libx264 veryfast
    cmd_primary = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-vf", vf_chain,
        "-c:v", "h264_videotoolbox",
        "-b:v", "5000k",
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-shortest",
        str(out_video_path),
    ]
    cmd_fallback = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-vf", vf_chain,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-shortest",
        str(out_video_path),
    ]
    try:
        subprocess.run(cmd_primary, check=True)
    except Exception:
        subprocess.run(cmd_fallback, check=True)


def _subtitle_style() -> str:
    return (
        "force_style="
        "'FontName=SF Pro Display,"
        "FontSize=24,"
        "PrimaryColour=&H00FFFFFF,"
        "SecondaryColour=&H000000FF,"
        "OutlineColour=&H00000000,"
        "BackColour=&H80000000,"
        "Bold=1,"
        "Italic=0,"
        "Underline=0,"
        "StrikeOut=0,"
        "ScaleX=100,"
        "ScaleY=100,"
        "Spacing=0,"
        "Angle=0,"
        "BorderStyle=3,"
        "Outline=2,"
        "Shadow=2,"
        "Alignment=2,"
        "MarginL=40,"
        "MarginR=40,"
        "MarginV=40'"
    )


def _srt_to_ass(srt_path: Path, ass_path: Path) -> bool:
    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(srt_path),
            str(ass_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return ass_path.exists()
    except Exception:
        return False


def _build_sub_filter_from_srt(srt_path: Path, target_h: int) -> str:
    # Prefer ASS after conversion for more consistent styling; fallback to SRT
    ass_path = srt_path.with_suffix('.ass')
    if _srt_to_ass(srt_path, ass_path):
        ass_escaped = str(ass_path).replace("'", "\\'")
        return f"scale=-2:{target_h},ass=filename='{ass_escaped}',format=yuv420p"
    else:
        srt_escaped = str(srt_path).replace("'", "\\'")
        return f"scale=-2:{target_h},subtitles=filename='{srt_escaped}':{_subtitle_style()},format=yuv420p"


def _write_audio_srt(narration_text: str, audio_path: Path, srt_path: Path, intro_ms: int = 3000) -> None:
    lines = []
    
    # Try to parse timestamps from the narration text itself
    # Expected format: [00:00:00.000] Narration text
    timed_lines = re.findall(r"\[(\d{2}:\d{2}:\d{2}\.\d{3})\]\s*(.*)", narration_text)
    
    if timed_lines:
        for i, (timestamp, text) in enumerate(timed_lines, start=1):
            parts = timestamp.split(":")
            h, m = int(parts[0]), int(parts[1])
            s, ms = map(int, parts[2].split("."))
            start_ms = (h * 3600 + m * 60 + s) * 1000 + ms
            
            # Find the next timestamp to determine the end time
            if i < len(timed_lines):
                next_timestamp = timed_lines[i][0]
                next_parts = next_timestamp.split(":")
                next_h, next_m = int(next_parts[0]), int(next_parts[1])
                next_s, next_ms = map(int, next_parts[2].split("."))
                end_ms = (next_h * 3600 + next_m * 60 + next_s) * 1000 + next_ms
            else:
                # Last subtitle, make it last for a few seconds
                end_ms = start_ms + 3000

            def fmt(ms: int) -> str:
                h = ms // 3600000
                m = (ms % 3600000) // 60000
                sc = (ms % 60000) // 1000
                msr = ms % 1000
                return f"{h:02}:{m:02}:{sc:02},{msr:03}"

            lines.append(str(i))
            lines.append(f"{fmt(start_ms)} --> {fmt(end_ms)}")
            lines.append(text)
            lines.append("")
    
    # Fallback to original sentence splitting if no timestamps are found
    if not lines:
        dur_s = _ffprobe_duration_seconds(audio_path)
        if dur_s <= 0:
            dur_s = 4.0
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", narration_text.strip()) if s.strip()]
        if not sentences:
            sentences = [narration_text.strip() or ""]
        
        starts_with_welcome = sentences and sentences[0].lower().startswith("welcome")
        
        if intro_ms > 0 and not starts_with_welcome:
            lines.append("1")
            lines.append(f"00:00:00,000 --> 00:00:02,500")
            lines.append("Welcome!")
            lines.append("")
            start_idx = 2
        elif intro_ms > 0 and starts_with_welcome:
            lines.append("1")
            lines.append(f"00:00:00,000 --> 00:00:02,500")
            lines.append(sentences.pop(0))
            lines.append("")
            start_idx = 2
        else:
            start_idx = 1
        
        total_chars = sum(max(1, len(s)) for s in sentences)
        min_per_sentence = 1.2
        alloc = [max(min_per_sentence, dur_s * (len(s) / total_chars)) for s in sentences]
        scale = dur_s / sum(alloc) if sum(alloc) > 0 else 0
        alloc = [a * scale for a in alloc]

        t = intro_ms
        for i, (s, seg) in enumerate(zip(sentences, alloc), start=start_idx):
            start_ms = int(t)
            end_ms = int(t + seg * 1000)

            def fmt(ms: int) -> str:
                h = ms // 3600000
                m = (ms % 3600000) // 60000
                sc = (ms % 60000) // 1000
                msr = ms % 1000
                return f"{h:02}:{m:02}:{sc:02},{msr:03}"

            lines.append(str(i))
            lines.append(f"{fmt(start_ms)} --> {fmt(end_ms)}")
            lines.append(s)
            lines.append("")
            t = end_ms
            
    srt_path.write_text("\n".join(lines))


def compose_with_srt(
    video_path: Path,
    audio_path: Path,
    srt_path: Path,
    out_video_path: Path,
    crop_start_ms: Optional[int] = None,
    crop_end_ms: Optional[int] = None,
) -> None:
    # Build cropping args
    input_args = []
    duration_arg = []
    if crop_start_ms is not None and crop_end_ms is not None and crop_end_ms > crop_start_ms:
        start_s = float(crop_start_ms) / 1000.0
        duration_s = float(crop_end_ms - crop_start_ms) / 1000.0
        input_args = ["-ss", f"{start_s:.3f}"]
        duration_arg = ["-t", f"{duration_s:.3f}"]

    target_h = int(os.environ.get("AUTODEMO_SCALE_H", "720"))
    vf = _build_sub_filter_from_srt(srt_path, target_h)

    cmd_primary = [
        "ffmpeg", "-y",
        *input_args, "-i", str(video_path),
        *input_args, "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        *duration_arg,
        "-vf", vf,
        "-c:v", "h264_videotoolbox",
        "-b:v", "5000k",
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-shortest",
        str(out_video_path),
    ]
    cmd_fallback = [
        "ffmpeg", "-y",
        *input_args, "-i", str(video_path),
        *input_args, "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        *duration_arg,
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-shortest",
        str(out_video_path),
    ]
    try:
        subprocess.run(cmd_primary, check=True)
    except Exception:
        subprocess.run(cmd_fallback, check=True)


def _ffprobe_duration_seconds(path: Path) -> float:
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nk=1:nw=1", str(path)
        ]).decode("utf-8").strip()
        return float(out)
    except Exception:
        return 0.0


def align_video_to_audio(
    video_with_intro: Path,
    steps: Dict[str, Any],
    audio_path: Path,
    out_video_path: Path,
    intro_ms: int = 3000,
) -> None:
    """Create a new video where each step segment is stretched by freezing the last frame
    to align evenly with the narration audio length. Keeps the 3s intro intact.
    """
    target_h = int(os.environ.get("AUTODEMO_SCALE_H", "720"))
    tmp_dir = out_video_path.parent / "_align_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    audio_dur = _ffprobe_duration_seconds(audio_path)
    timeline = steps.get("timeline", [])
    num_steps = max(1, len(timeline))
    target_step_s = audio_dur / num_steps if audio_dur > 0 else 2.0

    segment_files: List[Path] = []

    # Intro segment
    if intro_ms > 0:
        intro_out = tmp_dir / "seg_intro.mp4"
        subprocess.run([
            "ffmpeg", "-y",
            "-ss", "0", "-t", f"{intro_ms/1000:.3f}",
            "-i", str(video_with_intro),
            "-vf", f"scale=-2:{target_h},format=yuv420p",
            "-r", "30",
            "-c:v", "h264_videotoolbox", "-b:v", "5000k",
            "-an", str(intro_out)
        ], check=True)
        segment_files.append(intro_out)

    # Step segments
    for idx, it in enumerate(timeline):
        # Add intro offset to the timestamps
        start_s = float(int(it.get("start_ms", 0))) / 1000.0 + (intro_ms / 1000.0)
        end_s = float(int(it.get("end_ms", int(it.get("start_ms", 0)) + 1000))) / 1000.0 + (intro_ms / 1000.0)
        seg_s = max(0.1, end_s - start_s)
        base = tmp_dir / f"seg_{idx:02d}.mp4"
        # extract
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(video_with_intro),
            "-ss", f"{start_s:.3f}",
            "-t", f"{seg_s:.3f}",
            "-vf", f"scale=-2:{target_h},format=yuv420p",
            "-r", "30",
            "-c:v", "h264_videotoolbox", "-b:v", "5000k",
            "-an", str(base)
        ], check=True)
        extend_s = max(0.0, target_step_s - seg_s)
        if extend_s > 0.01:
            ext = tmp_dir / f"seg_{idx:02d}_ext.mp4"
            subprocess.run([
                "ffmpeg", "-y",
                "-i", str(base),
                "-vf", f"tpad=stop_mode=clone:stop_duration={extend_s:.3f}",
                "-c:v", "h264_videotoolbox", "-b:v", "5000k",
                "-an", str(ext)
            ], check=True)
            segment_files.append(ext)
        else:
            segment_files.append(base)

    # Concat all segments
    list_path = tmp_dir / "list.txt"
    list_path.write_text("\n".join([f"file '{p.name}'" for p in segment_files]))
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-c:v", "h264_videotoolbox", "-b:v", "5000k",
        "-movflags", "+faststart",
        "-an", str(out_video_path)
    ], check=True)


def prepend_intro(
    title_text: str,
    input_video_path: Path,
    out_video_path: Path,
    width: int = 1280,
    height: int = 720,
    duration_s: float = 3.0,
    subtitle_text: str = "",
) -> None:
    # Build a modern, minimal intro with solid background and centered text
    # Concat intro (with silent audio) + input video, normalizing to target size
    # Use hardware acceleration when possible
    bg_color = "0x0B0F19"  # deep navy
    title = title_text.replace("'", "\'")
    sub = subtitle_text.replace("'", "\'") if subtitle_text else ""

    # Build animated, glowing title on a modern vignette background
    title_layer = (
        f"drawtext=font='Helvetica':text='{title}':fontcolor=white:fontsize=64:"
        f"x=(w-text_w)/2:y=(h-text_h)/2,"
        f"drawtext=font='Helvetica':text='{title}':fontcolor=0x33A1FF@0.35:fontsize=64:"
        f"x=(w-text_w)/2+2:y=(h-text_h)/2+2,"
        f"drawtext=font='Helvetica':text='{title}':fontcolor=0x33A1FF@0.35:fontsize=64:"
        f"x=(w-text_w)/2-2:y=(h-text_h)/2-2,"
        f"drawtext=font='Helvetica':text='{title}':fontcolor=0x33A1FF@0.35:fontsize=64:"
        f"x=(w-text_w)/2+2:y=(h-text_h)/2-2,"
        f"drawtext=font='Helvetica':text='{title}':fontcolor=0x33A1FF@0.35:fontsize=64:"
        f"x=(w-text_w)/2-2:y=(h-text_h)/2+2"
    )
    sub_layer = (
        f",drawtext=font='Helvetica':text='{sub}':fontcolor=0xFFFFFFAA:fontsize=28:"
        f"x=(w-text_w)/2:y=(h/2)+60" if subtitle_text else ""
    )

    # Fixed filter complex to ensure proper intro duration
    filter_complex = (
        f"[0:v]format=rgba,eq=brightness='0.03*sin(2*PI*t/3)',vignette=PI/6:eval=frame[bg];"
        f"[bg]{title_layer}{sub_layer},format=yuv420p,setsar=1[vintro];"
        f"[2:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p,setsar=1[vbody];"
        f"[2:a]aformat=sample_fmts=fltp:sample_rates=22050:channel_layouts=mono[abody];"
        f"[vintro][1:a][vbody][abody]concat=n=2:v=1:a=1[v][a]"
    )

    cmd_primary = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-t", f"{duration_s}", "-i", f"color=c={bg_color}:s={width}x{height}",
        "-f", "lavfi", "-t", f"{duration_s}", "-i", "anullsrc=channel_layout=mono:sample_rate=22050",
        "-i", str(input_video_path),
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "h264_videotoolbox",
        "-b:v", "5000k",
        "-c:a", "aac",
        "-movflags", "+faststart",
        str(out_video_path),
    ]

    cmd_fallback = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-t", f"{duration_s}", "-i", f"color=c={bg_color}:s={width}x{height}",
        "-f", "lavfi", "-t", f"{duration_s}", "-i", "anullsrc=channel_layout=mono:sample_rate=22050",
        "-i", str(input_video_path),
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac",
        "-movflags", "+faststart",
        str(out_video_path),
    ]

    try:
        subprocess.run(cmd_primary, check=True)
    except Exception:
        subprocess.run(cmd_fallback, check=True)


