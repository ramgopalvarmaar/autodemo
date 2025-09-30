import os
import subprocess
from pathlib import Path
import wave


def synthesize_voiceover(
    text: str, 
    out_path: Path, 
    voice: str = "Algenib", 
    use_gemini_tts: bool = True,
    tts_model: str = "gemini-2.5-flash-preview-tts"
) -> None:
    if use_gemini_tts:
        # Use Gemini 2.5 TTS via google-genai
        try:
            from google import genai
            from google.genai import types
        except Exception as e:
            raise RuntimeError("google-genai is not installed; pip install google-genai") from e

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=tts_model,
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                    )
                ),
            ),
        )

        # Extract PCM bytes and write a valid WAV container (24kHz mono, 16-bit)
        data = response.candidates[0].content.parts[0].inline_data.data
        if isinstance(data, str):
            # Some client versions may return base64 string
            import base64
            data = base64.b64decode(data)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(data)
        return

    # Fallback: macOS built-in TTS (AIFF)
    cmd = [
        "say",
        "-v",
        voice,
        "-o",
        str(out_path),
        text,
    ]
    subprocess.run(cmd, check=True)


