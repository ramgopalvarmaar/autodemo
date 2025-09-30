## AutoDemo — Generate polished app demos automatically

AutoDemo is a Python CLI that records scripted browser flows, generates natural narration, produces voiceover on macOS, and composes a clean demo video with captions.

**🚀 Now with Google Cloud Platform deployment support!** See [GCP_DEPLOYMENT.md](GCP_DEPLOYMENT.md) for cloud deployment instructions.

### Highlights
- **YAML flows**: Describe the demo steps declaratively (open URL, click, type, wait, etc.).
- **Playwright recording**: High-quality browser video with consistent viewport.
- **Narration generation**: Auto text narration from steps; optional LLM enhancement.
- **macOS TTS**: Create professional voiceover using the built-in `say` command.
- **FFmpeg composition**: Merge video + audio and export captions (SRT).

### Requirements
- macOS (for built-in TTS via `say`).
- Python 3.9+.
- FFmpeg installed and available on PATH.
- Playwright browsers installed.

### Install

1) Create and activate a virtualenv, then install dependencies:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

2) Verify FFmpeg:

```bash
ffmpeg -version
```

### Quickstart

1) Try the included example flow:

```bash
python -m autodemo record --flow examples/flow.yaml --out out
python -m autodemo narrate --flow examples/flow.yaml --steps out/steps.json --out out/narration.txt
python -m autodemo voiceover --text out/narration.txt --out out/narration.aiff --voice Samantha
python -m autodemo compose --video out/session.webm --audio out/narration.aiff --steps out/steps.json --out out/demo.mp4 --captions out/demo.srt
```

2) Or run the full pipeline in one command:

```bash
python -m autodemo run --flow examples/flow.yaml --out out/demo.mp4 --workdir out --voice Samantha
```

### Screen record + Gemini analysis (no YAML)

Set your Gemini API key:

```bash
export GEMINI_API_KEY=... 
```

Record your screen (macOS, allow Screen Recording permission):

```bash
python -m autodemo screenrecord --out out/screencap.mp4 --display 1 --fps 30 --duration 20
```

Analyze the video, generate narration with Gemini, synthesize voiceover, and compose:

```bash
python -m autodemo analyze-video --video out/screencap.mp4 --out out --voice Samantha
```

Outputs: `out/steps.json`, `out/narration.txt`, `out/narration.aiff`, `out/captions.srt`, and `out/demo_from_screen.mp4`.

### AI-Powered Intro Generation (New!)

Generate visually stunning welcome screens using AI:

```bash
# Enable AI intros globally
export AUTODEMO_USE_AI_INTRO=true
export AUTODEMO_AI_INTRO_STYLE=modern  # Options: modern, tech, corporate, creative

# Or use via API
curl -X POST http://localhost:8000/api/upload \
  -F "video=@demo.mp4" \
  -F "use_ai_intro=true" \
  -F "intro_style=tech"
```

Features:
- 🎨 Multiple visual styles (modern, tech, corporate, creative)
- 🚀 Hardware acceleration on Apple Silicon
- 💾 Intelligent caching for faster processing
- 🎯 Automatic product/brand detection
- 📱 Configurable resolution and duration

See [AI_INTRO_DOCUMENTATION.md](AI_INTRO_DOCUMENTATION.md) for detailed setup and usage.

### Web app (FastAPI + browser recording)

1) Set up env and install:

```bash
source $VIRTUAL_ENV_DIR/python39/bin/activate
pip install --index-url https://pypi.org/simple -r requirements.txt
```

2) Set `GEMINI_API_KEY` in the environment.

3) Run the server:

```bash
uvicorn server.main:app --reload --port 8000
```

4) Open `http://localhost:8000` and either:
- Record your screen in the browser and submit
- Or upload a video file

The server analyzes with Gemini (or local fallback), generates narration, voiceover, modern captions, and returns the composed video.

### YAML Flow format (minimal)

```yaml
title: "Playwright Website Demo"
viewport:
  width: 1280
  height: 720
steps:
  - name: "Open homepage"
    action: goto
    url: "https://playwright.dev"
  - name: "Open docs"
    action: click
    selector: "text=Docs"
  - name: "Search docs"
    action: fill
    selector: "input[type='search']"
    text: "get started"
  - name: "Submit search"
    action: press
    key: "Enter"
  - name: "Wait results"
    action: wait_for_selector
    selector: "text=Getting started"
  - name: "Pause for effect"
    action: wait
    seconds: 1.5
```

Supported actions: `goto`, `click`, `fill`, `type`, `press`, `wait_for_selector`, `wait`, `hover`, `scroll`, `screenshot`.

### LLM-enhanced narration (optional)
If you have an OpenAI API key, set `OPENAI_API_KEY` and add `--use-llm` to the `narrate` or `run` command. The tool will fall back to the built-in rule-based narration if the SDK or key is not available.

### Notes
- Video is captured as `.webm` when using Chromium. The composer re-encodes to `.mp4` with your voiceover.
- Captions (`.srt`) are generated from the actual step timings measured during recording.

## 🌐 Cloud Deployment

AutoDemo now supports deployment to Google Cloud Platform with the following features:

- **Cloud Run**: Serverless deployment for both frontend and backend
- **Cloud Storage**: Scalable file storage for videos and assets
- **Secret Manager**: Secure API key management
- **Cloud Build**: Automated CI/CD pipeline
- **Terraform**: Infrastructure as Code

### Quick Cloud Deploy

```bash
# Set your GCP project and API key
export PROJECT_ID="your-gcp-project-id"
export GEMINI_API_KEY="your-gemini-api-key"

# Setup GCP resources
./scripts/setup-gcp.sh

# Deploy to Cloud Run
./scripts/deploy.sh
```

For detailed instructions, see [GCP_DEPLOYMENT.md](GCP_DEPLOYMENT.md) and [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md).


