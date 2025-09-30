import sys
import json
from pathlib import Path
from autodemo.compose import (
    chapterized_align_video_to_audio,
    create_chapterized_audio,
    compose_with_srt,
    _split_narration,
    write_srt_for_chapterized_audio,
)

def main():
    if len(sys.argv) < 2:
        print("Usage: python recompose.py <job_id>")
        sys.exit(1)

    job_id = sys.argv[1]
    job_dir = Path("jobs") / job_id

    if not job_dir.exists():
        print(f"Error: Job directory not found for job_id: {job_id}")
        sys.exit(1)

    # Define paths
    steps_json_path = job_dir / "steps.json"
    narration_txt_path = job_dir / "narration.txt"
    audio_path = job_dir / "narration.wav"
    intro_concat_path = job_dir / "with_intro.mp4"
    aligned_path = job_dir / "aligned.mp4"
    srt_path = job_dir / "captions.srt"
    out_path = job_dir / "demo.mp4"

    # Check for necessary files
    required_files = [steps_json_path, narration_txt_path, audio_path, intro_concat_path]
    for f in required_files:
        if not f.exists():
            print(f"Error: Missing required file: {f}")
            sys.exit(1)

    print(f"Starting recomposition for job: {job_id}")

    # Load steps.json
    with open(steps_json_path, 'r') as f:
        steps_json = json.load(f)

    # Load narration.txt
    narration = narration_txt_path.read_text()
    num_timeline_steps = len(steps_json.get("timeline", []))
    narration = _split_narration(narration, num_timeline_steps)

    intro_ms = 3000

    # 1. Create chapterized audio
    print("Step 1: Creating chapterized audio...")
    narration_durations = create_chapterized_audio(narration, audio_path)
    print("...audio creation complete.")

    # 2. Align video to audio
    print("Step 2: Aligning video to audio...")
    chapterized_align_video_to_audio(
        intro_concat_path, steps_json, narration_durations, aligned_path, intro_ms=intro_ms
    )
    print("...alignment complete.")

    # 3. Generate SRT captions using exact TTS segment durations
    print("Step 3: Generating captions...")
    chapter_dur_s = 2.0
    write_srt_for_chapterized_audio(narration, narration_durations, srt_path, intro_ms=intro_ms, chapter_dur_s=chapter_dur_s)
    print("...captions generated.")

    # 4. Compose final video with SRT and audio offset to skip intro
    print("Step 4: Composing final video...")
    compose_with_srt(
        aligned_path,
        audio_path,
        srt_path,
        out_path,
        audio_offset_ms=intro_ms + int(chapter_dur_s * 1000),
    )
    print("...composition complete.")

    print(f"\nRecomposition successful! Final video at: {out_path}")

if __name__ == "__main__":
    main()
