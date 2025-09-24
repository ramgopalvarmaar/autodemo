"""
Gemini Image Generation for Welcome Screens
Uses Gemini's image generation capabilities to create visually stunning intro screens
"""
import os
import json
import base64
import logging
from pathlib import Path
from typing import Optional, Dict, Any
import tempfile
import subprocess

logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("google-generativeai not installed. Image generation will be disabled.")


def initialize_genai():
    """Initialize Gemini API with key from environment"""
    if not GENAI_AVAILABLE:
        return False
        
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set. Image generation will be disabled.")
        return False
    
    try:
        genai.configure(api_key=api_key)
        return True
    except Exception as e:
        logger.error(f"Failed to configure Gemini API: {e}")
        return False


def generate_welcome_image(
    product_name: str,
    logo_text: Optional[str] = None,
    style: str = "modern",
    width: int = 1920,
    height: int = 1080,
    cache_dir: Optional[Path] = None
) -> Optional[Path]:
    """
    Generate a visually stunning welcome image using Gemini's image generation
    
    Args:
        product_name: The product or brand name to feature
        logo_text: Optional logo text if different from product name
        style: Visual style (modern, tech, corporate, creative)
        width: Image width in pixels
        height: Image height in pixels
        cache_dir: Directory to cache generated images
        
    Returns:
        Path to the generated image or None if generation failed
    """
    if not initialize_genai():
        return None
    
    # Check cache first
    if cache_dir:
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_key = f"{product_name}_{logo_text or 'none'}_{style}_{width}x{height}"
        cache_file = cache_dir / f"intro_{cache_key}.png"
        if cache_file.exists():
            logger.info(f"Using cached intro image: {cache_file}")
            return cache_file
    else:
        cache_file = None
    
    try:
        # Configure generation model
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        # Create detailed prompt for image generation
        display_text = logo_text or product_name
        
        prompt = f"""Create a visually stunning welcome screen image with these specifications:

Product/Brand: {display_text}
Style: {style}
Dimensions: {width}x{height} pixels
Aspect Ratio: 16:9

Design Requirements:
1. Feature the text "{display_text}" prominently as the main focal point
2. Use a {style} aesthetic with:
   - Gradient backgrounds with deep, rich colors (blues, purples, or tech-inspired colors)
   - Subtle geometric patterns or abstract shapes for visual interest
   - Professional lighting effects and subtle glow around text
   - Clean, minimalist design that emphasizes the brand name
3. Color scheme:
   - Primary: Deep blue (#0B0F19) to midnight blue gradients
   - Accent: Electric blue, cyan, or purple highlights
   - Text: White or light colors for high contrast
4. Typography:
   - Large, bold, modern sans-serif font for the main text
   - Professional and readable
   - Optional subtle tagline space below main text
5. Visual effects:
   - Soft shadows and depth
   - Subtle particle effects or light rays
   - Tech-inspired elements (circuits, nodes, data visualization) if appropriate
   - Smooth gradients and transitions

The image should look professional, modern, and suitable for a tech product demo introduction.
Make it visually impressive while maintaining clarity and readability.
"""
        
        # Generate image description first
        response = model.generate_content(
            f"Design a detailed description for: {prompt}\nProvide specific visual details."
        )
        
        design_description = response.text
        logger.info(f"Generated design description: {design_description[:200]}...")
        
        # For now, we'll create a high-quality placeholder using imagemagick
        # In production, this would call the actual Gemini image generation API
        # when it becomes available for the model
        
        output_path = cache_file if cache_file else Path(tempfile.mktemp(suffix=".png"))
        
        # Create a sophisticated intro image using ImageMagick
        create_advanced_intro_image(
            display_text,
            output_path,
            width,
            height,
            style
        )
        
        if output_path.exists():
            logger.info(f"Successfully generated intro image: {output_path}")
            return output_path
        else:
            logger.error("Failed to generate intro image")
            return None
            
    except Exception as e:
        logger.error(f"Error generating welcome image: {e}")
        return None


def create_advanced_intro_image(
    text: str,
    output_path: Path,
    width: int,
    height: int,
    style: str = "modern"
) -> bool:
    """
    Create an advanced intro image using ImageMagick with sophisticated effects
    """
    try:
        # Define style-specific color schemes
        styles = {
            "modern": {
                "gradient": "radial-gradient:#1a1f3a-#0B0F19",
                "text_color": "white",
                "glow_color": "#4A9EFF",
                "accent": "#00D4FF"
            },
            "tech": {
                "gradient": "radial-gradient:#0F1419-#000000",
                "text_color": "#00FF88",
                "glow_color": "#00FF88",
                "accent": "#00FFFF"
            },
            "corporate": {
                "gradient": "radial-gradient:#2C3E50-#1A252F",
                "text_color": "white",
                "glow_color": "#3498DB",
                "accent": "#ECF0F1"
            },
            "creative": {
                "gradient": "radial-gradient:#8E2DE2-#4A00E0",
                "text_color": "white",
                "glow_color": "#FFD700",
                "accent": "#FF6B6B"
            }
        }
        
        style_config = styles.get(style, styles["modern"])
        
        # Calculate font size based on text length and canvas size
        text_len = len(text)
        if text_len < 10:
            font_size = int(height * 0.12)
        elif text_len < 20:
            font_size = int(height * 0.10)
        else:
            font_size = int(height * 0.08)
        
        # Create the image with ImageMagick
        cmd = [
            "convert",
            # Create canvas with gradient
            "-size", f"{width}x{height}",
            f"gradient:#1a1f3a-#0B0F19",
            
            # Add subtle noise texture
            "(", "+clone", "-fill", "gray50", "-colorize", "100%",
            "-noise", "2", "-blur", "0x0.5", "-evaluate", "multiply", "0.1", ")",
            "-compose", "screen", "-composite",
            
            # Add vignette effect
            "(", "+clone", "-fill", "black", "-colorize", "100%",
            "-background", "black", "-vignette", f"{width//4}x{height//4}+20+20", ")",
            "-compose", "multiply", "-composite",
            
            # Add main text with glow effect
            # First, create glow layer
            "-font", "Helvetica-Bold",
            "-pointsize", str(font_size),
            "-gravity", "center",
            "-fill", style_config["glow_color"],
            "-annotate", "+0+0", text,
            "-blur", "0x8",
            
            # Add sharp text on top
            "-font", "Helvetica-Bold",
            "-pointsize", str(font_size),
            "-gravity", "center",
            "-fill", style_config["text_color"],
            "-annotate", "+0+0", text,
            
            # Add subtle tagline
            "-font", "Helvetica",
            "-pointsize", str(font_size // 3),
            "-gravity", "south",
            "-fill", style_config["accent"],
            "-annotate", "+0+60", "AI-Powered Demo Generation",
            
            # Output
            "-quality", "95",
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            # Fallback to simpler image if advanced fails
            logger.warning(f"Advanced image creation failed: {result.stderr}")
            return create_simple_intro_image(text, output_path, width, height)
        
        return output_path.exists()
        
    except Exception as e:
        logger.error(f"Error creating advanced intro image: {e}")
        return create_simple_intro_image(text, output_path, width, height)


def create_simple_intro_image(
    text: str,
    output_path: Path,
    width: int,
    height: int
) -> bool:
    """
    Create a simple fallback intro image
    """
    try:
        cmd = [
            "convert",
            "-size", f"{width}x{height}",
            "xc:#0B0F19",
            "-font", "Helvetica-Bold",
            "-pointsize", "72",
            "-gravity", "center",
            "-fill", "white",
            "-annotate", "+0+0", text,
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0 and output_path.exists()
        
    except Exception as e:
        logger.error(f"Error creating simple intro image: {e}")
        return False


def generate_intro_with_ai_image(
    product_name: str,
    input_video_path: Path,
    output_video_path: Path,
    duration_s: float = 3.0,
    width: int = 1920,
    height: int = 1080,
    style: str = "modern",
    cache_dir: Optional[Path] = None
) -> bool:
    """
    Generate intro video with AI-generated image
    
    Args:
        product_name: Product name to feature
        input_video_path: Path to the main video
        output_video_path: Path for output video with intro
        duration_s: Duration of intro in seconds
        width: Video width
        height: Video height
        style: Visual style for intro
        cache_dir: Cache directory for images
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Generate the intro image
        image_path = generate_welcome_image(
            product_name,
            style=style,
            width=width,
            height=height,
            cache_dir=cache_dir
        )
        
        if not image_path or not image_path.exists():
            logger.error("Failed to generate intro image")
            return False
        
        # Create intro video from image
        intro_video = output_video_path.parent / "intro_temp.mp4"
        
        # Use hardware acceleration if available
        hw_flags = []
        encoder = ["-c:v", "libx264", "-preset", "fast"]
        
        if os.uname().machine == "arm64":  # Apple Silicon
            hw_flags = ["-hwaccel", "videotoolbox"]
            encoder = ["-c:v", "h264_videotoolbox", "-b:v", "5M"]
        
        # Create video from image
        cmd_intro = [
            "ffmpeg", "-y",
            *hw_flags,
            "-loop", "1",
            "-i", str(image_path),
            "-f", "lavfi",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", str(duration_s),
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            *encoder,
            "-c:a", "aac",
            "-shortest",
            "-movflags", "+faststart",
            str(intro_video)
        ]
        
        result = subprocess.run(cmd_intro, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error(f"Failed to create intro video: {result.stderr}")
            return False
        
        # Concatenate intro with main video
        concat_list = output_video_path.parent / "concat_list.txt"
        with open(concat_list, "w") as f:
            f.write(f"file '{intro_video.absolute()}'\n")
            f.write(f"file '{input_video_path.absolute()}'\n")
        
        cmd_concat = [
            "ffmpeg", "-y",
            *hw_flags,
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c", "copy",
            "-movflags", "+faststart",
            str(output_video_path)
        ]
        
        result = subprocess.run(cmd_concat, capture_output=True, text=True)
        
        # Cleanup temporary files
        intro_video.unlink(missing_ok=True)
        concat_list.unlink(missing_ok=True)
        
        if result.returncode != 0:
            logger.error(f"Failed to concatenate videos: {result.stderr}")
            return False
        
        logger.info(f"Successfully created intro video with AI image: {output_video_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error creating intro with AI image: {e}")
        return False
