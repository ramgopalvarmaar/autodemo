from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict

import yaml


class Viewport(TypedDict, total=False):
    width: int
    height: int


class Step(TypedDict, total=False):
    name: str
    action: str
    url: str
    selector: str
    text: str
    key: str
    seconds: float
    x: int
    y: int


class Flow(TypedDict, total=False):
    title: str
    viewport: Viewport
    steps: List[Step]


def load_flow(path: Path) -> Flow:
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ValueError("Flow YAML must be a mapping at top level")
    data.setdefault("title", "Demo")
    data.setdefault("viewport", {"width": 1280, "height": 720})
    data.setdefault("steps", [])
    if not isinstance(data["steps"], list):
        raise ValueError("Flow 'steps' must be a list")
    return data  # type: ignore[return-value]


