"""Descoberta unificada de periféricos Logitech conectados."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from .g213_keyboard import G213Keyboard, find_g213_keyboard
from .ratbag_mouse import MouseDevice, list_ratbag_mice
from .v4l2_webcam import WebcamDevice, list_webcams

_GAMING_MODEL_RE = re.compile(
    r"\b(Logitech)\s+Gaming\s+(?:Keyboard|Mouse)\s+(G\d+\w*)\b",
    re.IGNORECASE,
)
_MARKETING_RE = re.compile(
    r"\b(?:LIGHTSYNC|LIGHTSPEED|Gaming\s+Mouse|Gaming\s+Keyboard|Prodigy|Wireless)\b",
    re.IGNORECASE,
)
_WEBCAM_PREFIX_RE = re.compile(
    r"^(?:Logitech\s+)?(?:HD\s+)?(Webcam\b.*)$",
    re.IGNORECASE,
)


def normalize_device_name(raw_name: str, kind: str = "") -> str:
    """Normaliza nomes longos de hardware para nomes de exibição limpos e concisos."""
    original = " ".join((raw_name or "").split())
    if not original:
        return ""

    name = _GAMING_MODEL_RE.sub(r"\1 \2", original)
    name = _MARKETING_RE.sub("", name)
    name = " ".join(name.split())

    is_webcam = kind.lower() == "webcam" or "webcam" in name.lower()
    if is_webcam:
        if _WEBCAM_PREFIX_RE.match(name):
            name = _WEBCAM_PREFIX_RE.sub(r"\1", name)
        else:
            name = re.sub(r"^(?:Logitech\s+)?HD\s+", "", name, flags=re.IGNORECASE)
        if name.lower().startswith("webcam"):
            name = "Webcam" + name[6:]

    name = " ".join(name.split())
    return name or original


@dataclass
class DiscoveredDevices:
    mice: List[MouseDevice] = field(default_factory=list)
    keyboard: Optional[G213Keyboard] = None
    webcams: List[WebcamDevice] = field(default_factory=list)


def discover_all() -> DiscoveredDevices:
    mice = list_ratbag_mice()
    for mouse in mice:
        mouse.raw_name = mouse.raw_name or mouse.name
        mouse.name = normalize_device_name(mouse.raw_name, kind="mouse")

    keyboard = find_g213_keyboard()
    if keyboard is not None:
        keyboard.raw_name = keyboard.raw_name or keyboard.name
        keyboard.name = normalize_device_name(keyboard.raw_name, kind="keyboard")

    webcams = list_webcams()
    for cam in webcams:
        cam.raw_name = cam.raw_name or cam.name
        cam.name = normalize_device_name(cam.raw_name, kind="webcam")

    return DiscoveredDevices(
        mice=mice,
        keyboard=keyboard,
        webcams=webcams,
    )
