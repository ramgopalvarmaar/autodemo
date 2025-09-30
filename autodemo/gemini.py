import os
import logging
from pathlib import Path
from typing import Any, Dict, List

import google.generativeai as genai

logger = logging.getLogger(__name__)


def _configure() -> None:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY is not set in the environment")
        raise RuntimeError("GEMINI_API_KEY is not set in the environment")
    logger.info("Configuring Gemini API with provided key")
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


def summarize_video_with_gemini(
    video_path: Path, model_name: str = "gemini-2.5-flash", brand_hint: str = ""
) -> Dict[str, Any]:
    logger.info(f"Starting Gemini video analysis for {video_path}, model {model_name}")
    _configure()

    try:
        logger.info(f"Reading video file: {video_path}")
        video_bytes = video_path.read_bytes()
        logger.info(f"Video file size: {len(video_bytes) / 1024:.2f} KB")
    except Exception as e:
        logger.error(f"Failed to read video file: {e}")
        raise RuntimeError("Failed to read video file") from e

    model = genai.GenerativeModel(
        model_name,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.4,
        },
    )

    prompt_lines = [
        "You are an expert product demo narrator. Given a short demo video, ",
        "identify the major steps and produce a concise, natural voiceover script.\n\n",
        "Return STRICT JSON matching this schema (no markdown, no comments):\n",
        "{\n",
        '  "timeline": [ { "name": string, "description": string, "start_ms": number, "end_ms": number } ],\n',
        '  "narration": string\n',
        "}\n\n",
        "Guidelines:\n",
        "- timeline.name: 3-8 words in Title Case (e.g., 'Open Project Dashboard').\n",
        "- timeline.description: 1-2 full sentences describing the user action.\n",
        "- narration: 60-90 words total, concise and conversational. Use short, punchy sentences.\n",
        "- narration: Return exactly N paragraphs separated by double newlines (\\n\\n), where N equals the number of timeline items.\n",
        "- narration: Each paragraph should be 15-30 words max (1-2 short sentences). Make it sound natural when spoken.\n",
        "- narration: Avoid verbose phrases. Be direct and clear, like a professional demo presenter speaking live.\n",
        "- timeline: Ensure start_ms and end_ms are monotonically increasing, cover the full video duration without overlap, and each step duration is at least 1.0s. If exact times are uncertain, distribute evenly across the total duration.\n",
    ]
    if brand_hint:
        prompt_lines.append(
            f"- Use the product name '{brand_hint}' if contextually appropriate.\n"
        )
    prompt_lines.append("- Do NOT output anything outside the JSON object.\n")
    prompt = "".join(prompt_lines)

    logger.info("Sending request to Gemini API with video bytes...")
    try:
        video_part = {"mime_type": "video/mp4", "data": video_bytes}
        resp = model.generate_content([prompt, video_part])
        text = (resp.text or "{}").strip()
        logger.info(f"Received response from Gemini (length: {len(text)})")
        logger.debug(f"Raw Gemini response: {text[:200]}...")
    except Exception as e:
        logger.error(f"Gemini API call failed: {e}")
        raise

    # Remove accidental code fences if present
    if text.startswith("```") or text.startswith("```json"):
        first_nl = text.find("\n")
        if first_nl != -1:
            body = text[first_nl + 1 :]
            if body.endswith("```"):
                body = body[:-3]
            text = body.strip()

    import json

    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError
        logger.info("Successfully parsed JSON response from Gemini")
    except Exception as e:
        logger.warning(f"Failed to parse JSON from Gemini response: {e}")
        data = {
            "timeline": [
                {"name": "Overview", "description": "Demonstration walkthrough."}
            ],
            "narration": text,
        }

    timeline = []
    for i, step in enumerate(data.get("timeline", [])):
        timeline.append(
            {
                "name": step.get("name", f"Step {i+1}"),
                "action": "scene",
                "start_ms": int(step.get("start_ms", 0)),
                "end_ms": int(step.get("end_ms", 0)),
            }
        )
    narration = data.get("narration", "")
    logger.info(
        f"Generated timeline with {len(timeline)} steps, narration length: {len(narration)}"
    )

    if _needs_rewrite(narration):
        logger.info("Narration needs rewrite, generating new narration...")
        bullets = [
            f"{item.get('name', f'Step {i+1}')} – {item.get('description', '')}"
            for i, item in enumerate(data.get("timeline", []))
        ]
        narration = generate_narration_with_gemini(
            "Screen Recording Demo", bullets, model_name=model_name
        )

    return {"timeline": timeline, "narration": narration}

def generate_narration_with_gemini(title: str, bullets: List[str], model_name: str = "gemini-2.5-pro") -> str:
    _configure()
    model = genai.GenerativeModel(model_name, generation_config={"temperature": 0.3, "top_p": 0.9, "top_k": 40})
    prompt = (
        "You are a professional product demo narrator. Given a title and bullet points, "
        "write a clear, concise voiceover script of 60-90 words total. Use short, natural sentences that sound good when spoken.\n"
        "Return the narration as exactly one paragraph per bullet, separated by double newlines (\\n\\n).\n"
        "Each paragraph should be 15-30 words max (1-2 short sentences). Be direct and conversational, like speaking live to an audience.\n"
        "Avoid verbose phrases, filler words, and overly formal language. Make every word count.\n\n"
        f"Title: {title}\n"
        f"Bullets:\n- " + "\n- ".join(bullets)
    )
    resp = model.generate_content(prompt)
    return (resp.text or "").strip()



def detect_brand_from_frames(
    frame_paths: List[Path], model_name: str = "gemini-2.5-flash"
) -> Dict[str, Any]:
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
            "temperature": 0.1,  # Lower temperature for more consistent detection
        },
    )
    # keep at most 6 frames
    frames = frame_paths[:6]
    parts = _load_image_parts(frames)
    prompt = (
        "Analyze these UI screenshots to identify the product/brand logo.\n\n"
        "LOGO IDENTIFICATION GUIDELINES:\n"
        "1. Look for logos in typical locations:\n"
        "   - Top-left corner (most common for app logos)\n"
        "   - Top-right corner\n"
        "   - Top center of navigation/header bars\n"
        "   - Center of the screen (for splash/welcome screens)\n\n"
        "2. A valid logo should be:\n"
        "   - A distinct brand symbol, icon, or wordmark\n"
        "   - Clearly visible and not blurry\n"
        "   - Minimum size: 40x40 pixels\n"
        "   - Maximum size: 600x600 pixels (avoid selecting entire headers)\n"
        "   - Not just text, buttons, or generic UI elements\n"
        "   - Consistently positioned across frames (if it appears in multiple frames)\n\n"
        "3. Bounding box accuracy:\n"
        "   - Provide tight bounds around ONLY the logo itself\n"
        "   - Do NOT include surrounding whitespace, navigation bars, or other UI elements\n"
        "   - Ensure x, y coordinates are the top-left corner of the logo\n"
        "   - Width and height should encompass just the logo\n\n"
        "4. Frame selection:\n"
        "   - Choose the frame where the logo is CLEAREST and most centered\n"
        "   - Prefer early frames (frame 0-2) as they often show the application header\n\n"
        "5. If NO clear logo is found:\n"
        "   - Set logo_bbox to null\n"
        "   - Still try to extract product_name from visible text\n\n"
        "Return STRICT JSON only:\n"
        "{\n"
        "  \"product_name\": string,\n"
        "  \"logo_text\": string,\n"
        "  \"logo_bbox\": { \"frame_index\": number, \"x\": number, \"y\": number, \"width\": number, \"height\": number } | null,\n"
        "  \"confidence\": \"high\" | \"medium\" | \"low\"\n"
        "}\n\n"
        "Notes:\n"
        "- frame_index is 0-based\n"
        "- All dimensions are in pixels\n"
        "- confidence reflects how certain you are about the logo location\n"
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
        confidence = str(data.get("confidence", "low"))
        bbox = data.get("logo_bbox")
        
        # Validate bounding box dimensions
        if bbox and isinstance(bbox, dict):
            try:
                bbox = {
                    "frame_index": int(bbox.get("frame_index", 0)),
                    "x": int(bbox.get("x", 0)),
                    "y": int(bbox.get("y", 0)),
                    "width": int(bbox.get("width", 0)),
                    "height": int(bbox.get("height", 0)),
                }
                
                # Validate dimensions
                if bbox["width"] < 40 or bbox["height"] < 40:
                    logger.warning(f"Logo too small: {bbox['width']}x{bbox['height']}, discarding")
                    bbox = None
                elif bbox["width"] > 600 or bbox["height"] > 600:
                    logger.warning(f"Logo too large: {bbox['width']}x{bbox['height']}, likely not a logo")
                    bbox = None
                elif bbox["x"] < 0 or bbox["y"] < 0:
                    logger.warning(f"Invalid coordinates: ({bbox['x']}, {bbox['y']}), discarding")
                    bbox = None
                elif confidence == "low":
                    logger.info("Low confidence logo detection, will require verification")
                    
            except Exception as e:
                logger.warning(f"Error parsing bbox: {e}")
                bbox = None
        else:
            bbox = None
            
        return {
            "product_name": product_name, 
            "logo_text": logo_text, 
            "logo_bbox": bbox,
            "confidence": confidence
        }
    except Exception as e:
        logger.error(f"Brand detection failed: {e}")
        return {"product_name": "", "logo_text": "", "logo_bbox": None, "confidence": "low"}

