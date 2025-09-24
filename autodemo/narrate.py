from typing import Any, Dict, List


def format_ms(ms: int) -> str:
    seconds, milliseconds = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"[{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}]"


def _fallback_narration(flow: Dict[str, Any], steps: Dict[str, Any]) -> str:
    title = flow.get("title", "Demo")
    lines = [f"[00:00:00.000] Let's explore {title}."]
    for item in steps.get("timeline", []):
        name = item.get("name", "this step")
        action = item.get("action", "action")
        start_ms = item.get("start_ms", 0)
        line = f"{format_ms(start_ms)} "
        if action == "goto":
            line += f"We open the page."
        elif action == "click":
            line += f"We click to navigate."
        elif action in ("fill", "type"):
            line += f"We enter some text."
        elif action == "press":
            line += f"We confirm the input."
        elif action == "wait_for_selector":
            line += f"We wait for the content to appear."
        elif action == "hover":
            line += f"We reveal a menu with hover."
        elif action == "scroll":
            line += f"We scroll to see more."
        elif action == "screenshot":
            line += f"We capture a quick screenshot."
        elif action == "wait":
            line += f"We pause briefly."
        else:
            line += f"Next, {name}."
        lines.append(line)
    lines.append("That's the overview. Thanks for watching.")
    return "\n".join(lines)


def _llm_try(flow: Dict[str, Any], steps: Dict[str, Any]) -> str:
    try:
        from openai import OpenAI

        client = OpenAI()
        title = flow.get("title", "Demo")
        bullets = []
        for item in steps.get("timeline", []):
            start_ms = item.get("start_ms", 0)
            bullets.append(
                f"- {format_ms(start_ms)} {item.get('name', 'step')}: {item.get('action', '')}"
            )
        prompt = (
            "You are a product demo narrator. Given a title and bullet points describing UI steps with timestamps, "
            "write a concise, friendly voiceover script (100-150 words) suitable for a narrated demo video. "
            "The output should be in SRT (SubRip Subtitle) format, including the timestamps. "
            "Avoid jargon, be clear, and keep a confident, helpful tone.\n\n"
            f"Title: {title}\nSteps:\n" + "\n".join(bullets)
        )
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return resp.choices[0].message.content.strip()  # type: ignore[no-any-return]
    except Exception:
        return _fallback_narration(flow, steps)


def generate_narration(
    flow: Dict[str, Any], steps: Dict[str, Any], use_llm: bool = False
) -> str:
    if use_llm:
        return _llm_try(flow, steps)
    return _fallback_narration(flow, steps)


