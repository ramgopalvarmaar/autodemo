import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from playwright.sync_api import sync_playwright


def _now_ms() -> int:
    return int(time.time() * 1000)


def record_flow(flow: Dict[str, Any], out_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    viewport = flow.get("viewport", {"width": 1280, "height": 720})
    video_dir = out_dir / "videos"
    video_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": viewport.get("width", 1280), "height": viewport.get("height", 720)},
            record_video_dir=str(video_dir),
        )
        page = context.new_page()

        start_ms = _now_ms()
        steps_timeline: List[Dict[str, Any]] = []
        for idx, step in enumerate(flow.get("steps", [])):
            step_name = step.get("name") or f"step_{idx+1}"
            action = step.get("action")
            t0 = _now_ms() - start_ms
            if action == "goto":
                page.goto(step["url"])  # type: ignore[index]
            elif action == "click":
                page.click(step["selector"])  # type: ignore[index]
            elif action == "fill":
                page.fill(step["selector"], step.get("text", ""))  # type: ignore[index]
            elif action == "type":
                page.type(step["selector"], step.get("text", ""))  # type: ignore[index]
            elif action == "press":
                page.press(step["selector"] if step.get("selector") else "body", step.get("key", "Enter"))  # type: ignore[index]
            elif action == "wait_for_selector":
                page.wait_for_selector(step["selector"])  # type: ignore[index]
            elif action == "wait":
                time.sleep(float(step.get("seconds", 1.0)))
            elif action == "hover":
                page.hover(step["selector"])  # type: ignore[index]
            elif action == "scroll":
                x = step.get("x", 0)
                y = step.get("y", 600)
                page.mouse.wheel(delta_x=x, delta_y=y)
            elif action == "screenshot":
                ss_path = out_dir / f"screenshot_{idx+1}.png"
                page.screenshot(path=str(ss_path))
            else:
                raise ValueError(f"Unsupported action: {action}")
            t1 = _now_ms() - start_ms
            steps_timeline.append({
                "name": step_name,
                "action": action,
                "start_ms": t0,
                "end_ms": t1,
            })

        page.wait_for_timeout(500)
        # Close to ensure video is saved
        context.close()
        browser.close()

    # The last recorded video is in the page's video path inside video_dir
    # Playwright names video files automatically; pick the newest webm
    videos = sorted(video_dir.glob("**/*.webm"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not videos:
        raise RuntimeError("No recorded video found")
    video_path = videos[0]

    steps_json = {
        "title": flow.get("title", "Demo"),
        "viewport": viewport,
        "timeline": steps_timeline,
    }
    return video_path, steps_json


