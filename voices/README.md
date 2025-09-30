# Voice Preview Files

This directory contains pre-generated voice preview files for the AutoDemo application.

## Generating Voice Preview Files

To generate the voice preview files, run the following command from the project root:

```bash
# Set your Gemini API key
export GEMINI_API_KEY="your-api-key-here"

# Run the generation script
python generate_voice_previews.py
```

This will create preview files for all available voices:
- `algenib_preview.wav`
- `kore_preview.wav`
- `charon_preview.wav`
- `zephyr_preview.wav`
- `puck_preview.wav`
- `fenrir_preview.wav`

## Voice Descriptions

Each voice has unique characteristics:
- **Algenib**: Bright and energetic
- **Kore**: Firm, middle pitch
- **Charon**: Informative, lower pitch
- **Zephyr**: Bright, higher pitch
- **Puck**: Upbeat, middle pitch
- **Fenrir**: Excitable, lower middle pitch

## Sample Content

Each voice preview includes:
1. A greeting with the voice name
2. Information about AutoDemo's capabilities
3. Demonstration of the voice's unique tone and style

The samples are randomized from a pool of messages, so running the script multiple times will generate different preview content.

## Cost Optimization

These files are pre-generated and served statically to avoid API costs from repeated TTS generation. Once generated, the files are cached and served directly without additional API calls.
