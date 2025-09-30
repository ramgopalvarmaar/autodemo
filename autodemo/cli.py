import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import click

from .flow import load_flow
from .record import record_flow
from .narrate import generate_narration
from .voiceover import synthesize_voiceover
from .compose import compose_video
from .screenrecord import screen_record_mac
from .analyze import analyze_video_with_gemini


@click.group()
def main() -> None:
    """AutoDemo CLI"""


@main.command()
@click.option("--flow", "flow_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "out_dir", type=click.Path(file_okay=False, path_type=Path), required=True)
def record(flow_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    flow = load_flow(flow_path)
    video_path, steps_json = record_flow(flow, out_dir)
    click.echo(str(video_path))
    (out_dir / "steps.json").write_text(json.dumps(steps_json, indent=2))


@main.command()
@click.option("--flow", "flow_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--steps", "steps_json_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "out_text_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--use-llm", is_flag=True, default=False)
def narrate(flow_path: Path, steps_json_path: Path, out_text_path: Path, use_llm: bool) -> None:
    flow = load_flow(flow_path)
    steps_data = json.loads(steps_json_path.read_text())
    narration = generate_narration(flow, steps_data, use_llm=use_llm)
    out_text_path.parent.mkdir(parents=True, exist_ok=True)
    out_text_path.write_text(narration)
    click.echo(str(out_text_path))


@main.command()
@click.option("--text", "text_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "out_audio_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--voice", type=str, default="Algenib")
def voiceover(text_path: Path, out_audio_path: Path, voice: str) -> None:
    text = text_path.read_text()
    out_audio_path.parent.mkdir(parents=True, exist_ok=True)
    synthesize_voiceover(text, out_audio_path, voice)
    click.echo(str(out_audio_path))


@main.command()
@click.option("--video", "video_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--audio", "audio_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--steps", "steps_json_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "out_video_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--captions", "captions_path", type=click.Path(dir_okay=False, path_type=Path), required=False)
def compose(video_path: Path, audio_path: Path, steps_json_path: Path, out_video_path: Path, captions_path: Optional[Path]) -> None:
    steps_data = json.loads(steps_json_path.read_text())
    out_video_path.parent.mkdir(parents=True, exist_ok=True)
    compose_video(video_path, audio_path, out_video_path, steps_data, captions_path)
    click.echo(str(out_video_path))


@main.command()
@click.option("--flow", "flow_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "final_out_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--workdir", type=click.Path(file_okay=False, path_type=Path), required=True)
@click.option("--voice", type=str, default="Algenib")
@click.option("--use-llm", is_flag=True, default=False)
def run(flow_path: Path, final_out_path: Path, workdir: Path, voice: str, use_llm: bool) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    flow = load_flow(flow_path)
    video_path, steps_json = record_flow(flow, workdir)
    (workdir / "steps.json").write_text(json.dumps(steps_json, indent=2))
    narration = generate_narration(flow, steps_json, use_llm=use_llm)
    (workdir / "narration.txt").write_text(narration)
    audio_path = workdir / "narration.wav"
    synthesize_voiceover(narration, audio_path, voice, use_gemini_tts=True)
    compose_video(video_path, audio_path, final_out_path, steps_json, captions_path=workdir / "captions.srt")
    click.echo(str(final_out_path))


@main.command("screenrecord")
@click.option("--out", "out_video_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--display", type=int, default=1, help="avfoundation display index")
@click.option("--duration", type=int, default=None, help="Duration in seconds (optional; Ctrl+C to stop otherwise)")
@click.option("--fps", type=int, default=30)
def screenrecord_cmd(out_video_path: Path, display: int, duration: Optional[int], fps: int) -> None:
    screen_record_mac(out_video_path, display=display, duration=duration, fps=fps)
    click.echo(str(out_video_path))


@main.command("analyze-video")
@click.option("--video", "video_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True)
@click.option("--out", "out_dir", type=click.Path(file_okay=False, path_type=Path), required=True)
@click.option("--voice", type=str, default="Algenib")
@click.option("--model", type=str, default="gemini-2.5-pro")
def analyze_video_cmd(video_path: Path, out_dir: Path, voice: str, model: str) -> None:
    steps_json, narration = analyze_video_with_gemini(video_path, out_dir, model_name=model)
    (out_dir / "steps.json").write_text(json.dumps(steps_json, indent=2))
    (out_dir / "narration.txt").write_text(narration)
    audio_path = out_dir / "narration.wav"
    synthesize_voiceover(narration, audio_path, voice, use_gemini_tts=True)
    final_out = out_dir / "demo_from_screen.mp4"
    compose_video(video_path, audio_path, final_out, steps_json, captions_path=out_dir / "captions.srt")
    click.echo(str(final_out))


@main.command("run-screen")
@click.option("--out", "final_out_path", type=click.Path(dir_okay=False, path_type=Path), required=True)
@click.option("--workdir", type=click.Path(file_okay=False, path_type=Path), required=True)
@click.option("--display", type=int, default=1)
@click.option("--duration", type=int, required=True, help="Recording duration in seconds")
@click.option("--fps", type=int, default=30)
@click.option("--voice", type=str, default="Algenib")
@click.option("--model", type=str, default="gemini-2.5-pro")
def run_screen_cmd(final_out_path: Path, workdir: Path, display: int, duration: int, fps: int, voice: str, model: str) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    raw_video = workdir / "screencap.mp4"
    screen_record_mac(raw_video, display=display, duration=duration, fps=fps)
    steps_json, narration = analyze_video_with_gemini(raw_video, workdir, model_name=model)
    (workdir / "steps.json").write_text(json.dumps(steps_json, indent=2))
    (workdir / "narration.txt").write_text(narration)
    audio_path = workdir / "narration.aiff"
    synthesize_voiceover(narration, audio_path, voice)
    compose_video(raw_video, audio_path, final_out_path, steps_json, captions_path=workdir / "captions.srt")
    click.echo(str(final_out_path))


if __name__ == "__main__":
    main()


