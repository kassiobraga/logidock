"""Descoberta unificada de periféricos Logitech conectados."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .g213_keyboard import G213Keyboard, find_g213_keyboard
from .ratbag_mouse import MouseDevice, list_ratbag_mice
from .v4l2_webcam import WebcamDevice, list_webcams


@dataclass
class DiscoveredDevices:
    mice: List[MouseDevice] = field(default_factory=list)
    keyboard: Optional[G213Keyboard] = None
    webcams: List[WebcamDevice] = field(default_factory=list)


def discover_all() -> DiscoveredDevices:
    return DiscoveredDevices(
        mice=list_ratbag_mice(),
        keyboard=find_g213_keyboard(),
        webcams=list_webcams(),
    )
