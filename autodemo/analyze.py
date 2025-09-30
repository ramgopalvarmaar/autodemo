import json
import subprocess
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

from .gemini import (
    detect_brand_from_frames,
    summarize_video_with_gemini,
)

try:
    from PIL import Image
    import google.generativeai as genai
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

logger = logging.getLogger(__name__)


def _ffprobe_duration_seconds(video_path: Path) -> Optional[float]:
    # First try: simple format duration
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nk=1:nw=1",
            str(video_path),
        ]
        out = subprocess.check_output(cmd).decode("utf-8").strip()
        if out and out.upper() != "N/A":
            return float(out)
    except Exception:
        pass

    # Second try: inspect video stream JSON
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-count_frames",
            "-show_entries",
            "stream=nb_read_frames,avg_frame_rate,duration",
            "-of",
            "json",
            str(video_path),
        ]
        out = subprocess.check_output(cmd).decode("utf-8")
        info = json.loads(out)
        streams = info.get("streams", [])
        if streams:
            st = streams[0]
            dur = st.get("duration")
            if isinstance(dur, str) and dur.upper() != "N/A":
                return float(dur)
            # Compute from frames and fps
            nb = st.get("nb_read_frames") or st.get("nb_frames")
            fps_str = st.get("avg_frame_rate") or "0/1"
            if isinstance(nb, str) and nb.isdigit():
                num, den = fps_str.split("/")
                try:
                    fps = float(num) / float(den)
                    if fps > 0:
                        return int(nb) / fps
                except Exception:
                    pass
    except Exception:
        pass

    # Last resort: parse stderr of ffmpeg -i for Duration: HH:MM:SS.xx
    try:
        proc = subprocess.run(["ffmpeg", "-i", str(video_path)], capture_output=True, text=True)
        err = proc.stderr or ""
        import re
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", err)
        if m:
            h = float(m.group(1)); mnt = float(m.group(2)); s = float(m.group(3))
            return h * 3600 + mnt * 60 + s
    except Exception:
        pass

    return None


def _extract_frames(video_path: Path, frames_dir: Path, fps: float = 1.0) -> List[Path]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    pattern = frames_dir / "frame_%04d.jpg"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps}",
        str(pattern),
    ]
    subprocess.run(cmd, check=True)
    return sorted(frames_dir.glob("frame_*.jpg"))


def _get_frame_dimensions(frame_path: Path) -> Optional[tuple[int, int]]:
    """Get the dimensions of a frame using ffprobe"""
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=p=0",
            str(frame_path)
        ]
        output = subprocess.check_output(cmd).decode("utf-8").strip()
        width, height = map(int, output.split(','))
        return (width, height)
    except Exception as e:
        logger.warning(f"Failed to get frame dimensions: {e}")
        return None


def _extract_logo_from_frame(
    frame_path: Path, 
    bbox: Dict[str, int], 
    output_path: Path
) -> Optional[Path]:
    """Extract logo from frame using bounding box coordinates with robust validation"""
    if not bbox or not frame_path.exists():
        logger.warning("Invalid bbox or frame path doesn't exist")
        return None
    
    # Get frame dimensions to validate bbox
    frame_dims = _get_frame_dimensions(frame_path)
    if not frame_dims:
        logger.warning("Could not determine frame dimensions")
        return None
    
    frame_width, frame_height = frame_dims
    x, y, w, h = bbox['x'], bbox['y'], bbox['width'], bbox['height']
    
    # Validate bbox is within frame boundaries
    if x < 0 or y < 0 or x + w > frame_width or y + h > frame_height:
        logger.warning(
            f"Bbox out of bounds: ({x},{y},{w},{h}) for frame {frame_width}x{frame_height}"
        )
        # Try to clip to valid boundaries
        x = max(0, min(x, frame_width - 1))
        y = max(0, min(y, frame_height - 1))
        w = min(w, frame_width - x)
        h = min(h, frame_height - y)
        
        if w < 40 or h < 40:
            logger.warning("Clipped bbox too small, aborting extraction")
            return None
    
    # Add reasonable padding (proportional to logo size, max 20px)
    padding = min(20, max(5, min(w, h) // 10))
    x_padded = max(0, x - padding)
    y_padded = max(0, y - padding)
    w_padded = min(frame_width - x_padded, w + (padding * 2))
    h_padded = min(frame_height - y_padded, h + (padding * 2))
    
    logger.info(
        f"Extracting logo: original bbox ({x},{y},{w},{h}), "
        f"with padding ({x_padded},{y_padded},{w_padded},{h_padded})"
    )
    
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(frame_path),
        "-vf", f"crop={w_padded}:{h_padded}:{x_padded}:{y_padded}",
        "-frames:v", "1",
        "-q:v", "2",  # High quality
        str(output_path)
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        
        # Validate the extracted image
        if not output_path.exists():
            logger.error("Logo extraction produced no output file")
            return None
            
        file_size = output_path.stat().st_size
        if file_size < 500:  # Less than 500 bytes is suspicious
            logger.warning(f"Extracted logo is suspiciously small: {file_size} bytes")
            return None
        
        # Verify image can be opened (if PIL is available)
        if PIL_AVAILABLE:
            try:
                img = Image.open(output_path)
                img_width, img_height = img.size
                if img_width < 30 or img_height < 30:
                    logger.warning(f"Extracted logo too small: {img_width}x{img_height}")
                    return None
                logger.info(f"Successfully extracted logo: {img_width}x{img_height}, {file_size} bytes")
            except Exception as e:
                logger.warning(f"Extracted file is not a valid image: {e}")
                return None
        
        logger.info(f"Extracted logo to {output_path} ({file_size} bytes)")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.warning(f"Failed to extract logo: {e.stderr.decode() if e.stderr else str(e)}")
        return None
    except Exception as e:
        logger.warning(f"Failed to extract logo: {e}")
        return None


def _verify_logo_with_gemini(
    logo_path: Path,
    model_name: str = "gemini-2.5-flash"
) -> Dict[str, Any]:
    """
    Verify if the extracted logo is valid using Gemini AI.
    
    Returns:
    {
        "is_valid": bool,
        "confidence": str,  # "high", "medium", "low"
        "reason": str
    }
    """
    if not logo_path.exists() or not PIL_AVAILABLE:
        return {"is_valid": False, "confidence": "low", "reason": "Logo file not found or PIL not available"}
    
    try:
        # Load and prepare the image
        from .gemini import _configure, _load_image_parts
        _configure()
        
        model = genai.GenerativeModel(
            model_name,
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.2,
            },
        )
        
        parts = _load_image_parts([logo_path])
        
        prompt = (
            "Carefully analyze this image to determine if it's a valid, usable company/product logo.\n\n"
            "VALIDATION CRITERIA:\n"
            "✓ A VALID logo should be:\n"
            "  - A clear, recognizable brand symbol, icon, wordmark, or combination mark\n"
            "  - Professional and intentionally designed (not accidental UI elements)\n"
            "  - The main focal point of the image (not just a small part)\n"
            "  - High enough quality to be displayed prominently\n"
            "  - Distinct and memorable\n\n"
            "✗ REJECT if the image contains:\n"
            "  - Random UI elements (buttons, icons, text snippets)\n"
            "  - Blurry, pixelated, or corrupted content\n"
            "  - Mostly empty space or whitespace\n"
            "  - Generic patterns or backgrounds\n"
            "  - Screenshot fragments that aren't logos\n"
            "  - Navigation elements, menu items, or toolbars\n"
            "  - File icons or system icons\n\n"
            "EXAMPLES OF VALID LOGOS:\n"
            "  - Company wordmark (e.g., 'Google', 'Amazon', 'Microsoft')\n"
            "  - Brand symbol (e.g., Apple's apple, Twitter's bird)\n"
            "  - Combination mark (symbol + wordmark)\n\n"
            "EXAMPLES OF INVALID:\n"
            "  - A small checkbox or button\n"
            "  - A piece of header bar with no clear logo\n"
            "  - Random text or UI labels\n"
            "  - Cropped or partial elements\n\n"
            "Return STRICT JSON only:\n"
            "{\n"
            "  \"is_valid\": boolean,\n"
            "  \"confidence\": \"high\" | \"medium\" | \"low\",\n"
            "  \"reason\": string (explain what you see and why it is/isn't a valid logo)\n"
            "}\n"
        )
        
        resp = model.generate_content([prompt, *parts])
        text = (resp.text or "{}").strip()
        
        # Parse JSON response
        if text.startswith("```"):
            first_nl = text.find("\n")
            if first_nl != -1:
                body = text[first_nl + 1:]
                if body.endswith("```"):
                    body = body[:-3]
                text = body.strip()
        
        data = json.loads(text)
        is_valid = data.get("is_valid", False)
        confidence = data.get("confidence", "low")
        reason = data.get("reason", "Unknown")
        
        # Additional validation: check image dimensions and quality
        if is_valid and PIL_AVAILABLE:
            try:
                img = Image.open(logo_path)
                width, height = img.size
                
                # Check if image is too small or has bad aspect ratio
                if width < 50 or height < 50:
                    logger.warning(f"Logo dimensions too small: {width}x{height}")
                    is_valid = False
                    confidence = "low"
                    reason = f"Image too small ({width}x{height}), likely not a proper logo"
                elif max(width, height) / min(width, height) > 8:
                    logger.warning(f"Logo aspect ratio suspicious: {width}x{height}")
                    # Don't reject, but lower confidence
                    if confidence == "high":
                        confidence = "medium"
                    reason += " (Note: unusual aspect ratio)"
            except Exception as e:
                logger.warning(f"Could not validate image dimensions: {e}")
        
        logger.info(f"Logo verification: valid={is_valid}, confidence={confidence}, reason={reason}")
        
        return {
            "is_valid": is_valid,
            "confidence": confidence,
            "reason": reason
        }
        
    except Exception as e:
        logger.warning(f"Logo verification failed: {e}")
        return {"is_valid": False, "confidence": "low", "reason": f"Verification error: {e}"}


def _extract_dominant_color(logo_path: Path) -> Optional[str]:
    """
    Extract the dominant color from a logo image.
    
    Returns:
        Hex color string (e.g., "0x1A2B3C") or None if extraction fails
    """
    if not logo_path.exists() or not PIL_AVAILABLE:
        logger.warning("Cannot extract color: logo path doesn't exist or PIL not available")
        return None
    
    try:
        # Open image and convert to RGB
        img = Image.open(logo_path)
        img = img.convert("RGB")
        
        # Resize for faster processing
        img = img.resize((150, 150), Image.Resampling.LANCZOS)
        
        # Get all pixels
        pixels = list(img.getdata())
        
        # Count color frequencies, excluding very light colors (likely background)
        color_counts = {}
        for r, g, b in pixels:
            # Skip very light colors (potential white backgrounds)
            if r > 240 and g > 240 and b > 240:
                continue
            # Skip very dark colors if they're too common (potential black text)
            if r < 15 and g < 15 and b < 15:
                continue
            
            # Round colors to reduce variation
            r_rounded = (r // 20) * 20
            g_rounded = (g // 20) * 20
            b_rounded = (b // 20) * 20
            
            color = (r_rounded, g_rounded, b_rounded)
            color_counts[color] = color_counts.get(color, 0) + 1
        
        if not color_counts:
            # Fallback to overall average if no suitable colors found
            logger.info("No suitable colors found, using default")
            return None
        
        # Get most common color
        dominant_color = max(color_counts, key=color_counts.get)
        
        # Darken the color for better background effect (make it 40% darker)
        r, g, b = dominant_color
        r = int(r * 0.4)
        g = int(g * 0.4)
        b = int(b * 0.4)
        
        # Convert to hex format for ffmpeg
        hex_color = f"0x{r:02X}{g:02X}{b:02X}"
        
        logger.info(f"Extracted dominant color: {hex_color}")
        return hex_color
        
    except Exception as e:
        logger.warning(f"Failed to extract dominant color: {e}")
        return None


def _fallback_summary(duration: float) -> Tuple[Dict[str, Any], str]:
    # Build a simple, professional timeline and narration without AI
    # Choose 3-5 steps based on duration
    candidate_names = [
        "Overview",
        "Navigate the Interface",
        "Perform an Action",
        "Review the Outcome",
        "Wrap Up",
    ]
    num_steps = 4 if duration >= 12 else 3
    segment = duration / num_steps
    timeline = []
    for i in range(num_steps):
        start_ms = int(i * segment * 1000)
        end_ms = int(min(duration, (i + 1) * segment) * 1000)
        timeline.append({
            "name": candidate_names[i],
            "action": "scene",
            "start_ms": start_ms,
            "end_ms": end_ms,
        })
    
    # Chapterized narration
    narration_chapters = [
        "In this short demo, I’ll walk you through the key steps of the experience.",
        "We begin with an overview to establish context, then move naturally through the main interface.",
        "Next, we perform a representative action so you can see how inputs and controls work together.",
        "After that, we review the outcome and highlight what’s most important to notice on the screen.",
        "By the end, you’ll have a clear sense of the flow and how to repeat it on your own.",
    ]
    
    narration = "\n\n".join(narration_chapters[:num_steps])
    return {"timeline": timeline}, narration


def analyze_video_with_gemini(
    video_path: Path,
    out_dir: Path,
    fps: float = 1.0,
    model_name: str = "gemini-2.5-flash",
) -> Tuple[Dict[str, Any], str]:
    logger.info(f"Starting video analysis for {video_path} with model {model_name}")
    out_dir.mkdir(parents=True, exist_ok=True)
    duration = _ffprobe_duration_seconds(video_path)
    logger.info(f"Video duration: {duration} seconds")

    if duration is None:
        duration = 8.0  # Fallback duration
        logger.warning(f"Could not determine video duration, falling back to {duration}s")

    try:
        # For now, we'll still extract a few frames for brand detection.
        # This could be consolidated into a single multimodal call in the future.
        frames = _extract_frames(video_path, out_dir / "frames", fps=fps)
        logger.info(f"Extracted {len(frames)} frames for brand detection")

        # Brand detection (best-effort; ignore errors)
        brand = {}
        logo_path = None
        if frames:
            logger.info("Starting brand detection...")
            try:
                brand = detect_brand_from_frames(frames, model_name=model_name)
                logger.info(f"Brand detection result: {brand}")
                
                # Extract logo if bounding box is available - with retry mechanism
                if brand.get("logo_bbox"):
                    bbox = brand["logo_bbox"]
                    frame_index = bbox.get("frame_index", 0)
                    
                    # Try primary frame first, then fallback to other early frames
                    frames_to_try = [frame_index]
                    # Add fallback frames (first 3 frames if not already in list)
                    for fallback_idx in [0, 1, 2]:
                        if fallback_idx < len(frames) and fallback_idx not in frames_to_try:
                            frames_to_try.append(fallback_idx)
                    
                    for attempt, try_frame_idx in enumerate(frames_to_try):
                        if try_frame_idx >= len(frames):
                            continue
                            
                        logger.info(f"Attempt {attempt + 1}: Trying to extract logo from frame {try_frame_idx}")
                        logo_output_path = out_dir / "extracted_logo.png"
                        
                        # Use the same bbox for all frames (assuming logo position is consistent)
                        logo_path = _extract_logo_from_frame(frames[try_frame_idx], bbox, logo_output_path)
                        
                        if logo_path:
                            logger.info(f"Logo extracted from frame {try_frame_idx}: {logo_path}")
                            
                            # Verify the extracted logo with Gemini
                            logger.info("Verifying extracted logo with AI...")
                            verification = _verify_logo_with_gemini(logo_path, model_name=model_name)
                            
                            if not verification.get("is_valid", False):
                                logger.warning(
                                    f"Logo verification failed for frame {try_frame_idx}: "
                                    f"{verification.get('reason', 'Unknown reason')}. "
                                    f"Confidence: {verification.get('confidence', 'low')}."
                                )
                                logo_path = None
                                # Try next frame
                                if attempt < len(frames_to_try) - 1:
                                    logger.info("Trying next frame...")
                                    continue
                            else:
                                logger.info(
                                    f"✓ Logo verified successfully from frame {try_frame_idx}: "
                                    f"{verification.get('reason', '')}. "
                                    f"Confidence: {verification.get('confidence', 'unknown')}"
                                )
                                # Extract dominant color from verified logo
                                logo_color = _extract_dominant_color(logo_path)
                                if logo_color:
                                    brand["logo_color"] = logo_color
                                    logger.info(f"✓ Extracted logo color: {logo_color}")
                                # Success! Break out of retry loop
                                break
                        else:
                            logger.warning(f"Failed to extract logo from frame {try_frame_idx}")
                            # Try next frame
                            if attempt < len(frames_to_try) - 1:
                                logger.info("Trying next frame...")
                                continue
                    
                    if not logo_path:
                        logger.warning("Failed to extract valid logo from any attempted frame")
                else:
                    logger.info("No logo bounding box detected")
            except Exception as e:
                logger.warning(f"Brand detection failed: {e}")
                brand = {"product_name": "", "logo_text": "", "logo_bbox": None}
        else:
            logger.warning("No frames extracted, skipping brand detection")

        brand_name = brand.get("product_name", "") if isinstance(brand, dict) else ""
        logger.info(f"Using brand hint: '{brand_name}'")

        logger.info("Starting video analysis with Gemini...")
        summary = summarize_video_with_gemini(
            video_path, model_name=model_name, brand_hint=brand_name
        )
        logger.info(f"Gemini analysis result: {summary}")

        timeline = summary.get("timeline", [])
        narration = summary.get("narration", "")
        logger.info(f"Timeline length: {len(timeline)}, Narration length: {len(narration)}")

        if not timeline or not narration:
            logger.warning(
                "Gemini analysis returned empty timeline or narration, using fallback"
            )
            fallback, narration = _fallback_summary(duration)
            timeline = fallback["timeline"]
        else:
            narration_segments = len([s for s in narration.split('\n\n') if s.strip()])
            if len(timeline) != narration_segments:
                logger.warning(
                    f"Timeline steps ({len(timeline)}) and narration segments ({narration_segments}) do not match. "
                    "This may indicate a problem with the Gemini response format. "
                    "Using Gemini narration as-is, but expect potential audio/video sync issues."
                )
            else:
                logger.info("Using Gemini-generated narration")

        # Normalize/repair timeline times to be monotonic and cover duration if missing/invalid
        try:
            total_ms = int((duration or 0) * 1000)
            n = max(1, len(timeline))
            # If any times are invalid, rebuild evenly
            invalid = False
            last_end = -1
            for i, step in enumerate(timeline):
                s = int(step.get("start_ms", -1))
                e = int(step.get("end_ms", -1))
                if s < 0 or e <= s or s < last_end:
                    invalid = True
                    break
                last_end = e
            if invalid:
                seg = max(1000, total_ms // n)
                rebuilt = []
                for i, step in enumerate(timeline):
                    s = i * seg
                    e = min(total_ms, (i + 1) * seg)
                    if e <= s:
                        e = s + 1000
                    rebuilt.append({
                        "name": step.get("name", f"Step {i+1}"),
                        "action": "scene",
                        "start_ms": s,
                        "end_ms": e,
                    })
                timeline = rebuilt
        except Exception:
            pass

        # Attach detected product name for downstream intro rendering
        if brand.get("product_name"):
            summary["product_name"] = brand.get("product_name")

    except Exception as e:
        logger.error(f"Gemini analysis failed with exception: {e}")
        logger.info("Falling back to generic narration")
        fallback, narration = _fallback_summary(duration)
        timeline = fallback["timeline"]

    steps_json = {
        "title": "Screen Recording Demo",
        "viewport": {"width": 1280, "height": 720},
        "timeline": timeline,
    }
    if "brand" in locals() and brand.get("product_name"):
        steps_json["product_name"] = brand.get("product_name")
    
    # Include logo information if available
    if "logo_path" in locals() and logo_path:
        steps_json["logo_path"] = str(logo_path)
        if "brand" in locals() and isinstance(brand, dict):
            steps_json["logo_text"] = brand.get("logo_text", "")
            if brand.get("logo_color"):
                steps_json["logo_color"] = brand.get("logo_color")

    logger.info(f"Final narration length: {len(narration)} characters")
    logger.info(f"Final timeline steps: {len(timeline)}")
    return steps_json, narration


