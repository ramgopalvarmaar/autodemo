import sys
import json
from pathlib import Path
from autodemo.compose import align_video_to_audio, _write_audio_srt, compose_with_srt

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

    intro_ms = 3000

    # 1. Align video to audio
    print("Step 1: Aligning video to audio...")
    align_video_to_audio(intro_concat_path, steps_json, audio_path, aligned_path, intro_ms=intro_ms)
    print("...alignment complete.")

    # 2. Generate SRT captions
    print("Step 2: Generating captions...")
    _write_audio_srt(narration, audio_path, srt_path, intro_ms=intro_ms)
    print("...captions generated.")

    # 3. Compose final video with SRT
    print("Step 3: Composing final video...")
    compose_with_srt(aligned_path, audio_path, srt_path, out_path)
    print("...composition complete.")

    print(f"\nRecomposition successful! Final video at: {out_path}")

if __name__ == "__main__":
    main()
