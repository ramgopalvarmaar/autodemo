"""
Configuration for video processing
"""
import os
from pathlib import Path

# Video processing settings
SCALE_HEIGHT = int(os.environ.get("AUTODEMO_SCALE_H", "720"))


# Model settings
DEFAULT_MODEL = os.environ.get("AUTODEMO_MODEL", "gemini-2.5-flash")
DEFAULT_VOICE = os.environ.get("AUTODEMO_VOICE", "Kore")

# AI Intro settings
USE_AI_INTRO = os.environ.get("AUTODEMO_USE_AI_INTRO", "false").lower() == "true"
AI_INTRO_STYLE = os.environ.get("AUTODEMO_AI_INTRO_STYLE", "modern")  # modern, tech, corporate, creative
# Fixed to ensure intro is exactly 3 seconds by default
AI_INTRO_DURATION = float(os.environ.get("AUTODEMO_AI_INTRO_DURATION", "3.0"))
# Ensure intro duration doesn't exceed 3 seconds for synchronization
MAX_INTRO_DURATION = 3.0
AI_INTRO_WIDTH = int(os.environ.get("AUTODEMO_AI_INTRO_WIDTH", "1920"))
AI_INTRO_HEIGHT = int(os.environ.get("AUTODEMO_AI_INTRO_HEIGHT", "1080"))

# Logging
import logging
LOG_LEVEL = os.environ.get("AUTODEMO_LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def print_config():
    """Print current configuration"""
    print("=== AutoDemo Configuration ===")
    print(f"Scale Height: {SCALE_HEIGHT}p")
    print(f"Default Model: {DEFAULT_MODEL}")
    print(f"Default Voice: {DEFAULT_VOICE}")
    print(f"\n--- AI Intro Settings ---")
    print(f"Use AI Intro: {USE_AI_INTRO}")
    print(f"AI Intro Style: {AI_INTRO_STYLE}")
    print(f"AI Intro Duration: {AI_INTRO_DURATION}s")
    print(f"AI Intro Resolution: {AI_INTRO_WIDTH}x{AI_INTRO_HEIGHT}")
    print("===============================")

if __name__ == "__main__":
    print_config()
