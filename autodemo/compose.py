import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import voiceover


def create_chapter_title_clip(
    title_text: str,
    out_path: Path,
    width: int = 1280,
    height: int = 720,
    duration_s: float = 2.0,
) -> None:
    bg_color = "0x0B0F19"
    title = title_text.replace("'", "\'")

    fade_dur = 0.5
    slide_dist = 40
    y_out_start_t = duration_s - fade_dur
    y_end = "(h-text_h)/2"
    y_in = f"((h-text_h)/2+{slide_dist}) - {slide_dist}*min(1,t/{fade_dur})"
    y_out = f"((h-text_h)/2) - {slide_dist}*min(1,(t-{y_out_start_t})/{fade_dur})"
    y_expr = f"if(lt(t,{fade_dur}),{y_in},if(lt(t,{y_out_start_t}),{y_end},{y_out}))"
    alpha_expr = f"if(lt(t,{fade_dur}),t/{fade_dur},if(lt(t,{y_out_start_t}),1,1-((t-{y_out_start_t})/{fade_dur})))"

    filter_complex = (
        f"color=c={bg_color}:s={width}x{height}:d={duration_s},format=yuv420p[bg];"
        f"[bg]vignette,zoompan=z='1.05':d={duration_s*25}:s={width}x{height}[bganim];"
        f"[bganim]drawtext="
        f"font='Helvetica-Bold':text='{title}':fontcolor=white:fontsize=56:"
        f"x=(w-text_w)/2:"
        f"y='{y_expr}':"
        f"alpha='{alpha_expr}'[v];"
        f"anullsrc=channel_layout=mono:sample_rate=22050:d={duration_s}[a]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "[a]",
        "-t", str(duration_s),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


def _split_narration(narration: str, num_segments: int) -> str:
    if '\n\n' in narration:
        return narration
    
    sentences = re.split(r'(?<=[.!?])\s+', narration.strip())
    if len(sentences) < num_segments:
        # Not enough sentences to split, return as is
        return narration

    # Distribute sentences among segments
    seg_size = len(sentences) // num_segments
    extra = len(sentences) % num_segments
    
    parts = []
    start = 0
    for i in range(num_segments):
        end = start + seg_size + (1 if i < extra else 0)
        parts.append(" ".join(sentences[start:end]))
        start = end
        
    return "\n\n".join(parts)


def create_chapterized_audio(
    narration_text: str,
    out_audio_path: Path,
    chapter_dur_s: float = 2.0,
    voice: str = "Algenib",
    tts_model: str = "gemini-2.5-flash-preview-tts"
) -> List[float]:
    narration_parts = [p.strip() for p in narration_text.split('\n\n') if p.strip()]

    tmp_dir = out_audio_path.parent / "_audio_tmp"
    tmp_dir.mkdir(exist_ok=True, parents=True)

    part_audio_files = []
    part_durations = []
    for i, part in enumerate(narration_parts):
        part_path = tmp_dir / f"part_{i}.wav"
        voiceover.synthesize_voiceover(part, part_path, voice=voice, tts_model=tts_model)
        part_audio_files.append(part_path)
        part_durations.append(_ffprobe_duration_seconds(part_path))

    silent_clip_path = tmp_dir / "silence.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"anullsrc=channel_layout=mono:sample_rate=24000",
        "-t", str(chapter_dur_s),
        str(silent_clip_path)
    ], check=True, capture_output=True)

    file_list_path = tmp_dir / "audio_files.txt"
    with open(file_list_path, "w") as f:
        for i, audio_file in enumerate(part_audio_files):
            if i > 0:
                f.write(f"file '{silent_clip_path.resolve()}'\n")
            f.write(f"file '{audio_file.resolve()}'\n")
    
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(file_list_path),
        "-c", "copy",
        str(out_audio_path)
    ], check=True, capture_output=True)

    return part_durations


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
    """Professional subtitle styling optimized for short, readable captions"""
    return (
        "force_style="
        "'FontName=Helvetica Neue,"
        "FontSize=28,"  # Slightly smaller for better readability
        "PrimaryColour=&H00FFFFFF,"
        "SecondaryColour=&H000000FF,"
        "OutlineColour=&H00000000,"
        "BackColour=&H9A000000,"
        "Bold=1,"
        "Italic=0,"
        "Underline=0,"
        "StrikeOut=0,"
        "ScaleX=100,"
        "ScaleY=100,"
        "Spacing=0.3,"  # Tighter letter spacing for professionalism
        "Angle=0,"
        "BorderStyle=1,"
        "Outline=2,"  # Slightly thicker outline for better contrast
        "Shadow=2,"  # More prominent shadow for readability
        "Alignment=2,"
        "MarginL=60,"  # More horizontal margin for cleaner look
        "MarginR=60,"
        "MarginV=70'"  # More bottom margin to keep subtitles above UI elements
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


def _write_audio_srt(narration_text: str, audio_path: Path, srt_path: Path, intro_ms: int = 3000, chapter_dur_s: float = 2.0) -> None:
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
    
    # Fallback to sentence/paragraph splitting if no timestamps are found
    if not lines:
        dur_s = _ffprobe_duration_seconds(audio_path)
        if dur_s <= 0:
            dur_s = 4.0
        
        sentences = [s.strip() for s in narration_text.split('\n\n') if s.strip()]
        if not sentences:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", narration_text.strip()) if s.strip()]
        if not sentences:
            sentences = [narration_text.strip() or ""]

        start_idx = 1
        
        total_chars = sum(max(1, len(s)) for s in sentences)
        min_per_sentence = 1.2
        alloc = [max(min_per_sentence, dur_s * (len(s) / total_chars)) for s in sentences]
        scale = dur_s / sum(alloc) if sum(alloc) > 0 else 0
        alloc = [a * scale for a in alloc]

        # Start after intro and the first chapter card so captions/narration don't appear too early
        t = intro_ms + int(chapter_dur_s * 1000)
        for i, (s, seg) in enumerate(zip(sentences, alloc), start=start_idx):
            if i > start_idx:
                t += chapter_dur_s * 1000
            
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


def _split_into_sentences(text: str) -> List[str]:
    """Split text into sentences intelligently"""
    # Split on sentence-ending punctuation followed by space
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]


def write_srt_for_chapterized_audio(
    narration_text: str,
    part_durations_s: List[float],
    srt_path: Path,
    intro_ms: int = 3000,
    chapter_dur_s: float = 2.0,
) -> None:
    """Write SRT with sentence-level subtitles for professional appearance.

    - Starts after intro and a first chapter title card (chapter_dur_s)
    - Inserts chapter_dur_s silence between parts
    - Uses the exact measured TTS durations for each segment
    - Breaks each paragraph into individual sentences for better readability
    """
    # Split narration into paragraphs (one per timeline step)
    paragraphs = [s.strip() for s in narration_text.split('\n\n') if s.strip()]
    if not paragraphs:
        paragraphs = [narration_text.strip() or ""]

    # Align counts conservatively
    count = min(len(paragraphs), len(part_durations_s))
    paragraphs = paragraphs[:count]
    part_durations_s = part_durations_s[:count]

    def fmt(ms: int) -> str:
        h = ms // 3600000
        m = (ms % 3600000) // 60000
        sc = (ms % 60000) // 1000
        msr = ms % 1000
        return f"{h:02}:{m:02}:{sc:02},{msr:03}"

    lines: List[str] = []
    subtitle_index = 1
    
    # Start after intro and first chapter card
    t_ms = intro_ms + int(chapter_dur_s * 1000)
    
    for i in range(count):
        # Add chapter pause before this segment (except for first)
        if i > 0:
            t_ms += int(chapter_dur_s * 1000)
        
        paragraph = paragraphs[i]
        segment_duration_ms = int(part_durations_s[i] * 1000)
        segment_start_ms = t_ms
        segment_end_ms = t_ms + segment_duration_ms
        
        # Break paragraph into sentences
        sentences = _split_into_sentences(paragraph)
        if not sentences:
            sentences = [paragraph]
        
        # Calculate total characters to distribute time proportionally
        total_chars = sum(len(s) for s in sentences)
        if total_chars == 0:
            total_chars = 1
        
        # Distribute the segment duration across sentences based on character count
        sentence_start_ms = segment_start_ms
        for j, sentence in enumerate(sentences):
            # Proportional duration based on sentence length
            char_ratio = len(sentence) / total_chars
            sentence_duration_ms = int(segment_duration_ms * char_ratio)
            
            # Ensure minimum subtitle display time of 1.5 seconds for readability
            sentence_duration_ms = max(1500, sentence_duration_ms)
            
            # For last sentence, extend to end of segment
            if j == len(sentences) - 1:
                sentence_end_ms = segment_end_ms
            else:
                sentence_end_ms = min(sentence_start_ms + sentence_duration_ms, segment_end_ms)
            
            # Add small delay (200ms) before subtitle appears to match speech timing
            display_start_ms = sentence_start_ms + 200
            
            lines.append(str(subtitle_index))
            lines.append(f"{fmt(display_start_ms)} --> {fmt(sentence_end_ms)}")
            lines.append(sentence)
            lines.append("")
            
            sentence_start_ms = sentence_end_ms
            subtitle_index += 1
        
        t_ms = segment_end_ms

    srt_path.write_text("\n".join(lines))


def compose_with_srt(
    video_path: Path,
    audio_path: Path,
    srt_path: Path,
    out_video_path: Path,
    crop_start_ms: Optional[int] = None,
    crop_end_ms: Optional[int] = None,
    audio_offset_ms: Optional[int] = None,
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

    audio_input_prefix: List[str] = []
    if audio_offset_ms is not None and audio_offset_ms > 0:
        audio_input_prefix = ["-itsoffset", f"{audio_offset_ms/1000.0:.3f}"]

    cmd_primary = [
        "ffmpeg", "-y",
        *input_args, "-i", str(video_path),
        *audio_input_prefix, *input_args, "-i", str(audio_path),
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
        *audio_input_prefix, *input_args, "-i", str(audio_path),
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


def compose_with_srt_plus(
    video_path: Path,
    audio_path: Path,
    srt_path: Path,
    out_video_path: Path,
    crop_start_ms: Optional[int] = None,
    crop_end_ms: Optional[int] = None,
    audio_offset_ms: Optional[int] = None,
    background_color: Optional[str] = None,
    canvas_width: int = 1280,
    canvas_height: int = 720,
    overlays: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Compose with subtitles plus optional background padding and 2D overlays.

    Overlays schema (each item):
      {
        "type": "text" | "box",
        "start_ms": int, "end_ms": int,
        # text
        "text": str, "x": int, "y": int, "fontsize": int, "color": str,
        # box
        "x": int, "y": int, "w": int, "h": int, "color": str, "thickness": int
      }
    Colors can be in hex like "#FF0000" or ffmpeg format like "white" or "0xRRGGBB".
    """
    # Build cropping args
    input_args = []
    duration_arg = []
    if crop_start_ms is not None and crop_end_ms is not None and crop_end_ms > crop_start_ms:
        start_s = float(crop_start_ms) / 1000.0
        duration_s = float(crop_end_ms - crop_start_ms) / 1000.0
        input_args = ["-ss", f"{start_s:.3f}"]
        duration_arg = ["-t", f"{duration_s:.3f}"]

    target_h = int(os.environ.get("AUTODEMO_SCALE_H", str(canvas_height)))

    # Build subtitle layer (ASS preferred)
    sub_layer = _build_sub_filter_from_srt(srt_path, target_h)
    # _build_sub_filter_from_srt already includes scale and format, but we need to pad/background and overlays.
    # Rebuild chain manually to have full control.
    # Extract whether we ended up with ass or subtitles path
    ass_path = srt_path.with_suffix('.ass')
    if ass_path.exists():
        subs = f"ass=filename='{str(ass_path).replace("'", "\\'")}'"
    else:
        srt_escaped = str(srt_path).replace("'", "\\'")
        subs = f"subtitles=filename='{srt_escaped}':{_subtitle_style()}"

    # Normalize color input
    def _normalize_color(c: Optional[str]) -> Optional[str]:
        if not c:
            return None
        c = c.strip()
        if c.startswith('#'):
            # convert #RRGGBB to 0xRRGGBB
            return '0x' + c[1:]
        return c

    bg = _normalize_color(background_color)

    vf_parts: List[str] = []
    # Scale video to target height first
    vf_parts.append(f"scale=-2:{target_h}")
    # Optional pad to canvas with background color
    if canvas_width and canvas_height and (canvas_height == target_h or True):
        # Ensure final output is exactly canvas size
        pad_color = bg or "black"
        vf_parts.append(
            f"pad={canvas_width}:{canvas_height}:(ow-iw)/2:(oh-ih)/2:color={pad_color}"
        )
    # Subtitles layer
    vf_parts.append(subs)
    # Custom overlays
    for ov in overlays or []:
        try:
            start_s = max(0.0, float(int(ov.get('start_ms', 0))) / 1000.0)
            end_s = max(start_s + 0.001, float(int(ov.get('end_ms', int(ov.get('start_ms', 0)) + 1000))) / 1000.0)
            enable = f"enable='between(t,{start_s:.3f},{end_s:.3f})'"
            typ = str(ov.get('type', ''))
            color = _normalize_color(ov.get('color')) or 'white'

            if typ == 'text':
                txt = str(ov.get('text', ''))
                x = int(ov.get('x', 20))
                y = int(ov.get('y', 20))
                fontsize = int(ov.get('fontsize', 28))
                safe_txt = txt.replace("'", "\\'")
                vf_parts.append(
                    f"drawtext=font='Helvetica-Bold':text='{safe_txt}':fontcolor={color}:fontsize={fontsize}:x={x}:y={y}:{enable}"
                )
            elif typ == 'arrow':
                # Render arrow using unicode arrows via drawtext. Direction: right (→), left (←), up (↑), down (↓)
                direction = str(ov.get('direction', 'right')).lower()
                arrow_char = '→'
                if direction == 'left':
                    arrow_char = '←'
                elif direction == 'up':
                    arrow_char = '↑'
                elif direction == 'down':
                    arrow_char = '↓'
                x = int(ov.get('x', 20))
                y = int(ov.get('y', 20))
                fontsize = int(ov.get('fontsize', 48))
                vf_parts.append(
                    f"drawtext=font='Helvetica-Bold':text='{arrow_char}':fontcolor={color}:fontsize={fontsize}:x={x}:y={y}:{enable}"
                )
            elif typ == 'box':
                x = int(ov.get('x', 100))
                y = int(ov.get('y', 100))
                w = int(ov.get('w', 200))
                h = int(ov.get('h', 100))
                thickness = int(ov.get('thickness', 3))
                vf_parts.append(
                    f"drawbox=x={x}:y={y}:w={w}:h={h}:color={color}@0.9:t={thickness}:{enable}"
                )
            else:
                # unsupported overlay types are ignored gracefully
                pass
        except Exception:
            continue

    # Always finish with standard pixel format
    vf_parts.append("format=yuv420p")
    vf_chain = ",".join(vf_parts)

    audio_input_prefix: List[str] = []
    if audio_offset_ms is not None and audio_offset_ms > 0:
        audio_input_prefix = ["-itsoffset", f"{audio_offset_ms/1000.0:.3f}"]

    cmd_primary = [
        "ffmpeg", "-y",
        *input_args, "-i", str(video_path),
        *audio_input_prefix, *input_args, "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        *duration_arg,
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
        *input_args, "-i", str(video_path),
        *audio_input_prefix, *input_args, "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        *duration_arg,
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

def _ffprobe_duration_seconds(path: Path) -> float:
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nk=1:nw=1", str(path)
        ]).decode("utf-8").strip()
        return float(out)
    except Exception:
        return 0.0


def chapterized_align_video_to_audio(
    video_with_intro: Path,
    steps: Dict[str, Any],
    narration_durations: List[float],
    out_video_path: Path,
    intro_ms: int = 3000,
) -> None:
    """Create a new video where each step segment is stretched by freezing the last frame
    to align with its narration audio segment. Inserts chapter title clips.
    """
    target_h = int(os.environ.get("AUTODEMO_SCALE_H", "720"))
    tmp_dir = out_video_path.parent / "_align_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    timeline = steps.get("timeline", [])
    if len(timeline) != len(narration_durations):
        raise ValueError(
            f"Timeline steps ({len(timeline)}) and narration segments ({len(narration_durations)}) do not match."
        )

    segment_files: List[Path] = []
    viewport = steps.get("viewport", {"width": 1280, "height": 720})
    width = viewport.get("width", 1280)
    height = viewport.get("height", 720)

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
        chapter_title = it.get("name", f"Chapter {idx + 1}")
        chapter_clip_path = tmp_dir / f"chapter_{idx:02d}.mp4"
        create_chapter_title_clip(chapter_title, chapter_clip_path, width, height)
        segment_files.append(chapter_clip_path)

        start_s = float(int(it.get("start_ms", 0))) / 1000.0 + (intro_ms / 1000.0)
        end_s = float(int(it.get("end_ms", int(it.get("start_ms", 0)) + 1000))) / 1000.0 + (intro_ms / 1000.0)
        seg_s = max(0.1, end_s - start_s)
        base = tmp_dir / f"seg_{idx:02d}.mp4"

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

        target_step_s = narration_durations[idx]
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
    logo_path: Optional[Path] = None,
    logo_color: Optional[str] = None,
) -> None:
    # Build a modern, minimal intro with solid background and centered text
    # Concat intro (with silent audio) + input video, normalizing to target size
    # Use hardware acceleration when possible
    # Use adaptive background color from logo if available
    bg_color = logo_color if logo_color else "0x0B0F19"  # use logo color or default to deep navy
    title = title_text.replace("'", "\'")
    sub = subtitle_text.replace("'", "\'") if subtitle_text else ""
    fade_dur = 0.8
    slide_dist = 50

    y_expr = f"(h/2) - {slide_dist} * (1 - min(1, t/{fade_dur}))"
    alpha_expr = f"min(1, t/{fade_dur})"

    # Animated title with glow by layering multiple drawtext calls
    glow_offsets = [(2, 2), (-2, -2), (2, -2), (-2, 2)]
    glow_draws = []
    for x_off, y_off in glow_offsets:
        glow_draws.append(
            f"drawtext=font='Helvetica-Bold':text='{title}':fontcolor=0x33A1FF@0.35:fontsize=64:"
            f"x=(w-text_w)/2+{x_off}:y='{y_expr}-30+{y_off}':alpha='{alpha_expr}'"
        )

    title_draw = (
        f"drawtext=font='Helvetica-Bold':text='{title}':fontcolor=white:fontsize=64:"
        f"x=(w-text_w)/2:y='{y_expr}-30':alpha='{alpha_expr}'"
    )

    title_layer = ",".join(glow_draws + [title_draw])

    sub_layer = ""
    if sub:
        sub_y_expr = f"h/2+40 - {slide_dist} * (1 - min(1, t/{fade_dur}))"
        sub_alpha_expr = f"min(1, t/{fade_dur}*0.8)"
        sub_layer = (
            f",drawtext=font='Helvetica':text='{sub}':fontcolor=0xFFFFFFAA:fontsize=28:"
            f"x=(w-text_w)/2:y='{sub_y_expr}':alpha='{sub_alpha_expr}'"
        )

    # Add logo overlay if logo_path is provided
    if logo_path and logo_path.exists():
        # Scale logo to reasonable size (max 300px width, centered) and maintain aspect ratio
        logo_scale = "scale='min(300,iw)':-1"  # Scale to max 300px width, maintain aspect ratio
        # Center the logo horizontally and place it 25% from the top (above title)
        logo_position = "x=(W-w)/2:y=H*0.25"
        
        # Combine background with text and logo using overlay
        # Logo centered above the title text
        if sub_layer:
            filter_complex = (
                f"[0:v]format=rgba,eq=brightness='0.03*sin(2*PI*t/3)',vignette=PI/6:eval=frame[bg];"
                f"[bg]{title_layer}{sub_layer}[text_layer];"
                f"[3:v]{logo_scale}[logo];"
                f"[text_layer][logo]overlay={logo_position},format=yuv420p,setsar=1[vintro];"
                f"[2:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p,setsar=1[vbody];"
                f"[2:a]aformat=sample_fmts=fltp:sample_rates=22050:channel_layouts=mono[abody];"
                f"[vintro][1:a][vbody][abody]concat=n=2:v=1:a=1[v][a]"
            )
        else:
            filter_complex = (
                f"[0:v]format=rgba,eq=brightness='0.03*sin(2*PI*t/3)',vignette=PI/6:eval=frame[bg];"
                f"[bg]{title_layer}[text_layer];"
                f"[3:v]{logo_scale}[logo];"
                f"[text_layer][logo]overlay={logo_position},format=yuv420p,setsar=1[vintro];"
                f"[2:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p,setsar=1[vbody];"
                f"[2:a]aformat=sample_fmts=fltp:sample_rates=22050:channel_layouts=mono[abody];"
                f"[vintro][1:a][vbody][abody]concat=n=2:v=1:a=1[v][a]"
            )
    else:
        # Original filter without logo
        filter_complex = (
            f"[0:v]format=rgba,eq=brightness='0.03*sin(2*PI*t/3)',vignette=PI/6:eval=frame[bg];"
            f"[bg]{title_layer}{sub_layer},format=yuv420p,setsar=1[vintro];"
            f"[2:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p,setsar=1[vbody];"
            f"[2:a]aformat=sample_fmts=fltp:sample_rates=22050:channel_layouts=mono[abody];"
            f"[vintro][1:a][vbody][abody]concat=n=2:v=1:a=1[v][a]"
        )

    # Build input arguments based on whether logo is available
    input_args = [
        "-f", "lavfi", "-t", f"{duration_s}", "-i", f"color=c={bg_color}:s={width}x{height}",
        "-f", "lavfi", "-t", f"{duration_s}", "-i", "anullsrc=channel_layout=mono:sample_rate=22050",
        "-i", str(input_video_path),
    ]
    
    # Add logo input if available
    if logo_path and logo_path.exists():
        input_args.extend(["-i", str(logo_path)])

    cmd_primary = [
        "ffmpeg", "-y",
        *input_args,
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
        *input_args,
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


