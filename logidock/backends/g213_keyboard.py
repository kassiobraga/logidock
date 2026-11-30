"""Backend HID++ para o teclado Logitech G213 Prodigy (046d:c336)."""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass
from typing import List, Optional

LOGITECH_VID = "0000046D"
G213_PID = "0000C336"


@dataclass
class G213Keyboard:
    name: str
    hidraw_paths: List[str]
    writable: bool
    raw_name: str = ""

    @property
    def control_path(self) -> Optional[str]:
        # No G213, a segunda interface hidraw (geralmente o maior numero) e o canal HID++ de RGB.
        writable_paths = [p for p in self.hidraw_paths if os.access(p, os.W_OK)]
        if writable_paths:
            return writable_paths[-1]
        return self.hidraw_paths[-1] if self.hidraw_paths else None


def find_g213_keyboard() -> Optional[G213Keyboard]:
    matched_paths: List[str] = []
    name = "Logitech G213 Prodigy"

    for uevent_path in sorted(glob.glob("/sys/class/hidraw/hidraw*/device/uevent")):
        try:
            content = open(uevent_path, "r", encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if f"{LOGITECH_VID}:{G213_PID}" in content.upper():
            hidraw_name = os.path.basename(os.path.dirname(os.path.dirname(uevent_path)))
            dev_path = f"/dev/{hidraw_name}"
            matched_paths.append(dev_path)
            for line in content.splitlines():
                if line.startswith("HID_NAME="):
                    name = line.split("=", 1)[1].strip()

    if not matched_paths:
        return None

    writable = any(os.access(p, os.W_OK) for p in matched_paths)
    return G213Keyboard(name=name, hidraw_paths=matched_paths, writable=writable, raw_name=name)


def _send_packet(kb: G213Keyboard, packet: bytes) -> None:
    if len(packet) != 20:
        raise ValueError("Pacote HID++ do G213 deve ter exatamente 20 bytes.")
    last_err: Optional[Exception] = None
    # Tenta primeiro o canal de controle (ultimo hidraw), com fallback nos demais
    candidates = list(reversed(kb.hidraw_paths))
    for dev_path in candidates:
        if not os.access(dev_path, os.W_OK):
            continue
        fd = None
        try:
            fd = os.open(dev_path, os.O_RDWR | os.O_NONBLOCK)
            written = os.write(fd, packet)
            if written == 20:
                return
        except OSError as exc:
            last_err = exc
        finally:
            if fd is not None:
                os.close(fd)
    if last_err:
        raise last_err
    raise PermissionError(
        "Sem permissão de escrita em /dev/hidraw*. Instale a regra udev em data/udev/99-logidock-logitech.rules."
    )


def set_fixed_color(
    kb: G213Keyboard,
    r: int,
    g: int,
    b: int,
    zone: int = 0,
    brightness: int = 100,
) -> None:
    """Define cor fixa. zone=0 aplica no teclado inteiro; zone=1..5 aplica por zona."""
    scale = max(0, min(100, int(brightness))) / 100.0
    sr = max(0, min(255, int(round(r * scale))))
    sg = max(0, min(255, int(round(g * scale))))
    sb = max(0, min(255, int(round(b * scale))))
    packet = bytes([
        0x11, 0xFF, 0x0C, 0x3A,
        zone & 0xFF,
        0x01,
        sr & 0xFF, sg & 0xFF, sb & 0xFF,
        0x02,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    ])
    _send_packet(kb, packet)


def set_breathing(kb: G213Keyboard, r: int, g: int, b: int, speed_ms: int = 2500, brightness: int = 100) -> None:
    """Ativa efeito respiração."""
    speed_ms = max(500, min(65535, int(speed_ms)))
    brightness = max(1, min(100, int(brightness)))
    packet = bytes([
        0x11, 0xFF, 0x0C, 0x3A,
        0x00,
        0x02,
        r & 0xFF, g & 0xFF, b & 0xFF,
        (speed_ms >> 8) & 0xFF,
        speed_ms & 0xFF,
        0x00,
        brightness & 0xFF,
        0, 0, 0, 0, 0, 0, 0,
    ])
    _send_packet(kb, packet)


def set_color_cycle(kb: G213Keyboard, speed_ms: int = 4000, brightness: int = 100) -> None:
    """Ativa efeito ciclo de cores RGB."""
    speed_ms = max(500, min(65535, int(speed_ms)))
    brightness = max(1, min(100, int(brightness)))
    packet = bytes([
        0x11, 0xFF, 0x0C, 0x3A,
        0x00,
        0x03,
        0, 0, 0, 0, 0,
        (speed_ms >> 8) & 0xFF,
        speed_ms & 0xFF,
        brightness & 0xFF,
        0, 0, 0, 0, 0, 0,
    ])
    _send_packet(kb, packet)


def turn_off(kb: G213Keyboard) -> None:
    set_fixed_color(kb, 0, 0, 0, zone=0)
