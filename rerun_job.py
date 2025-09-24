import sys
import json
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent.resolve()))

from autodemo.compose import align_video_to_audio, _write_audio_srt, compose_with_srt, prepend_intro
from autodemo.analyze import analyze_video_with_gemini
from autodemo.tts import synthesize_voiceover

def main():
    if len(sys.argv) < 2:
        print("Usage: python rerun_job.py <job_id>")
        sys.exit(1)

    job_id = sys.argv[1]
    # Go up one level to the project root before accessing the jobs directory
    job_dir = Path(__file__).parent.parent / "jobs" / job_id

    if not job_dir.exists():
        print(f"Error: Job directory not found for job_id: {job_id}")
        sys.exit(1)

    # Define paths
    raw_path = job_dir / "input.mp4"
    steps_json_path = job_dir / "steps.json"
    narration_txt_path = job_dir / "narration.txt"
    audio_path = job_dir / "narration.wav"
    intro_concat_path = job_dir / "with_intro.mp4"
    aligned_path = job_dir / "aligned.mp4"
    srt_path = job_dir / "captions.srt"
    out_path = job_dir / "demo.mp4"

    # Check for necessary files
    if not raw_path.exists():
        print(f"Error: Missing required file: {raw_path}")
        sys.exit(1)

    print(f"Starting to rerun job: {job_id}")

    # 1. Analyze video
    print("Step 1: Analyzing video...")
    steps_json, narration = analyze_video_with_gemini(raw_path, job_dir)
    steps_json_path.write_text(json.dumps(steps_json, indent=2))
    narration_txt_path.write_text(narration)
    print("...analysis complete.")

    # 2. Synthesize voiceover
    print("Step 2: Synthesizing voiceover...")
    synthesize_voiceover(narration, audio_path, "Kore", use_gemini_tts=True)
    print("...voiceover complete.")

    # 3. Prepend intro
    print("Step 3: Prepending intro...")
    product_name = steps_json.get("product_name", "Autodemo")
    prepend_intro(product_name, raw_path, intro_concat_path)
    print("...intro prepended.")

    intro_ms = 3000

    # 4. Align video to audio
    print("Step 4: Aligning video to audio...")
    align_video_to_audio(intro_concat_path, steps_json, audio_path, aligned_path, intro_ms=intro_ms)
    print("...alignment complete.")

    # 5. Generate SRT captions
    print("Step 5: Generating captions...")
    _write_audio_srt(narration, audio_path, srt_path, intro_ms=intro_ms)
    print("...captions generated.")

    # 6. Compose final video with SRT
    print("Step 6: Composing final video...")
    compose_with_srt(aligned_path, audio_path, srt_path, out_path)
    print("...composition complete.")

    print(f"\nRe-run successful! Final video at: {out_path}")

if __name__ == "__main__":
    main()
