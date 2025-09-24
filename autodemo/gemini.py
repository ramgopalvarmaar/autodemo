import os
from pathlib import Path
from typing import Any, Dict, List

import google.generativeai as genai


def _configure() -> None:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in the environment")
    genai.configure(api_key=api_key)


def _load_image_parts(frame_paths: List[Path]) -> List[Dict[str, Any]]:
    parts: List[Dict[str, Any]] = []
    for path in frame_paths:
        data = path.read_bytes()
        parts.append({"mime_type": "image/jpeg", "data": data})
    return parts


def _needs_rewrite(narration: str) -> bool:
    text = narration.strip()
    if not text:
        return True
    # Very short or mostly single words
    words = [w for w in text.replace("\n", " ").split(" ") if w]
    long_words = [w for w in words if len(w) >= 4]
    if len(words) < 25 or len(long_words) < max(10, int(0.4 * len(words))):
        return True
    # No sentence punctuation
    if "." not in text and "!" not in text and "?" not in text:
        return True
    return False


def summarize_frames_with_gemini(frame_paths: List[Path], duration_s: float, model_name: str = "gemini-2.5-flash", brand_hint: str = "") -> Dict[str, Any]:
    _configure()
    model = genai.GenerativeModel(
        model_name,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.4,
        },
    )
    # Limit to 10 frames for latency; evenly spread if more
    max_frames = 10
    if len(frame_paths) > max_frames:
        step = max(1, len(frame_paths) // max_frames)
        frame_paths = frame_paths[::step][:max_frames]

    parts = _load_image_parts(frame_paths)
    prompt_lines = [
        "You are an expert product demo analyst. Given a sequence of screenshots from a short demo video, ",
        "identify the major steps a presenter is demonstrating and produce a narration script.\n\n",
        "Return STRICT JSON matching this schema (no markdown, no comments):\n",
        "{\n",
        "  \"timeline\": [ { \"name\": string, \"description\": string, \"start_ms\": number, \"end_ms\": number } ],\n",
        "  \"narration\": string\n",
        "}\n\n",
        "Guidelines:\n",
        "- timeline.name: 3-8 words in Title Case (e.g., 'Open Project Dashboard').\n",
        "- timeline.description: 1-2 full sentences describing the user action.\n",
        "- narration: 120-160 words, full sentences, friendly and professional.\n",
    ]
    if brand_hint:
        prompt_lines.append(f"- Use the product name '{brand_hint}' if contextually appropriate.\n")
    prompt_lines.append("- Do NOT output anything outside the JSON object.\n")
    prompt = "".join(prompt_lines)
    resp = model.generate_content([prompt, *parts])
    text = (resp.text or "{}").strip()
    # Remove accidental code fences if present
    if text.startswith("```") or text.startswith("```json"):
        first_nl = text.find("\n")
        if first_nl != -1:
            body = text[first_nl + 1 :]
            if body.endswith("```"):
                body = body[:-3]
            text = body.strip()
    # Try parsing JSON; if it fails, wrap as narration-only
    import json
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError
    except Exception:
        data = {"timeline": [{"name": "Overview", "description": "Demonstration walkthrough."}], "narration": text}

    # Map timeline to approximate times across duration
    timeline = []
    for i, step in enumerate(data.get("timeline", [])):
        timeline.append({
            "name": step.get("name", f"Step {i+1}"),
            "action": "scene",
            "start_ms": int(step.get("start_ms", 0)),
            "end_ms": int(step.get("end_ms", 0)),
        })
    narration = data.get("narration", "")
    if _needs_rewrite(narration):
        bullets = [
            f"{item.get('name', f'Step {i+1}')} – {item.get('description', '')}"
            for i, item in enumerate(data.get("timeline", []))
        ]
        narration = generate_narration_with_gemini("Screen Recording Demo", bullets, model_name=model_name)
    return {"timeline": timeline, "narration": narration}


def generate_narration_with_gemini(title: str, bullets: List[str], model_name: str = "gemini-2.5-pro") -> str:
    _configure()
    model = genai.GenerativeModel(model_name, generation_config={"temperature": 0.35, "top_p": 0.9, "top_k": 40})
    prompt = (
        "You are a professional product demo narrator. Given a title and bullet points, "
        "write a clear, engaging voiceover script of 130-170 words. Use full sentences, cohesive flow, and a helpful tone.\n"
        "Do NOT return bullets; return a single paragraph.\n\n"
        f"Title: {title}\n"
        f"Bullets:\n- " + "\n- ".join(bullets)
    )
    resp = model.generate_content(prompt)
    return (resp.text or "").strip()



def detect_brand_from_frames(frame_paths: List[Path], model_name: str = "gemini-2.5-pro") -> Dict[str, Any]:
    """Attempt to detect product/brand name and an approximate logo bbox.

    Returns structure:
    {
      "product_name": str | "",
      "logo_text": str | "",
      "logo_bbox": {"frame_index": int, "x": int, "y": int, "width": int, "height": int} | null
    }
    """
    _configure()
    model = genai.GenerativeModel(
        model_name,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.2,
        },
    )
    # keep at most 6 frames
    frames = frame_paths[:6]
    parts = _load_image_parts(frames)
    prompt = (
        "From these UI screenshots, extract the likely product or brand name visible on screen.\n"
        "If a logo or distinct brand wordmark is visible, also return an approximate bounding box for it.\n"
        "Return STRICT JSON only:\n"
        "{\n"
        "  \"product_name\": string,\n"
        "  \"logo_text\": string,\n"
        "  \"logo_bbox\": { \"frame_index\": number, \"x\": number, \"y\": number, \"width\": number, \"height\": number } | null\n"
        "}\n"
        "Notes:\n"
        "- frame_index is 0-based against the provided frames order.\n"
        "- If unsure, set product_name to an empty string and logo_bbox to null.\n"
    )
    try:
        resp = model.generate_content([prompt, *parts])
        text = (resp.text or "{}").strip()
        if text.startswith("```") or text.startswith("```json"):
            first_nl = text.find("\n")
            if first_nl != -1:
                body = text[first_nl + 1 :]
                if body.endswith("```"):
                    body = body[:-3]
                text = body.strip()
        import json
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("brand JSON not dict")
        # normalize
        product_name = str(data.get("product_name", "") or "")
        logo_text = str(data.get("logo_text", "") or "")
        bbox = data.get("logo_bbox")
        if bbox and isinstance(bbox, dict):
            try:
                bbox = {
                    "frame_index": int(bbox.get("frame_index", 0)),
                    "x": int(bbox.get("x", 0)),
                    "y": int(bbox.get("y", 0)),
                    "width": int(bbox.get("width", 0)),
                    "height": int(bbox.get("height", 0)),
                }
            except Exception:
                bbox = None
        else:
            bbox = None
        return {"product_name": product_name, "logo_text": logo_text, "logo_bbox": bbox}
    except Exception:
        return {"product_name": "", "logo_text": "", "logo_bbox": None}

