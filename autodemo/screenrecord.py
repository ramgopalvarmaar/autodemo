import subprocess
from pathlib import Path
from typing import Optional


def screen_record_mac(out_video_path: Path, display: int = 1, mic_device: Optional[str] = None, duration: Optional[int] = None, fps: int = 30) -> None:
    # Uses ffmpeg avfoundation on macOS. Requires System Settings -> Screen Recording permission.
    # List devices: ffmpeg -f avfoundation -list_devices true -i ""
    out_video_path.parent.mkdir(parents=True, exist_ok=True)
    input_device = f"{display}:none"
    cmd = [
        "ffmpeg", "-y",
        "-f", "avfoundation",
        "-framerate", str(fps),
        "-i", input_device,
    ]
    if duration:
        cmd.extend(["-t", str(duration)])
    cmd.extend([
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        str(out_video_path),
    ])
    subprocess.run(cmd, check=True)


