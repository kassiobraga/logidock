"""Backend V4L2 em Python puro (via fcntl.ioctl) para webcams Logitech / UVC."""
from __future__ import annotations

import ctypes
import fcntl
import glob
import os
from dataclasses import dataclass, field
from typing import Dict, List

VIDIOC_QUERYCAP = 0x80685600
VIDIOC_QUERYCTRL = 0xC0445624
VIDIOC_QUERYMENU = 0xC02C5625
VIDIOC_G_CTRL = 0xC008561B
VIDIOC_S_CTRL = 0xC008561C

V4L2_CAP_VIDEO_CAPTURE = 0x00000001
V4L2_CAP_DEVICE_CAPS = 0x80000000

V4L2_CTRL_TYPE_INTEGER = 1
V4L2_CTRL_TYPE_BOOLEAN = 2
V4L2_CTRL_TYPE_MENU = 3
V4L2_CTRL_FLAG_DISABLED = 0x0001
V4L2_CTRL_FLAG_READ_ONLY = 0x0004
V4L2_CTRL_FLAG_NEXT_CTRL = 0x80000000


class _V4l2Capability(ctypes.Structure):
    _fields_ = [
        ("driver", ctypes.c_char * 16),
        ("card", ctypes.c_char * 32),
        ("bus_info", ctypes.c_char * 32),
        ("version", ctypes.c_uint32),
        ("capabilities", ctypes.c_uint32),
        ("device_caps", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32 * 3),
    ]


class _V4l2QueryCtrl(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_uint32),
        ("type", ctypes.c_uint32),
        ("name", ctypes.c_char * 32),
        ("minimum", ctypes.c_int32),
        ("maximum", ctypes.c_int32),
        ("step", ctypes.c_int32),
        ("default_value", ctypes.c_int32),
        ("flags", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32 * 2),
    ]


class _V4l2QueryMenu(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_uint32),
        ("index", ctypes.c_uint32),
        ("name", ctypes.c_char * 32),
        ("reserved", ctypes.c_uint32),
    ]


class _V4l2Control(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_uint32),
        ("value", ctypes.c_int32),
    ]


@dataclass
class WebcamControl:
    ctrl_id: int
    ctrl_type: int
    name: str
    minimum: int
    maximum: int
    step: int
    default_value: int
    value: int
    menu_items: Dict[int, str] = field(default_factory=dict)


@dataclass
class WebcamDevice:
    path: str
    name: str
    driver: str
    bus_info: str
    controls: List[WebcamControl] = field(default_factory=list)
    raw_name: str = ""


def _read_controls(fd: int) -> List[WebcamControl]:
    controls: List[WebcamControl] = []
    qctrl = _V4l2QueryCtrl()
    qctrl.id = V4L2_CTRL_FLAG_NEXT_CTRL

    while True:
        try:
            fcntl.ioctl(fd, VIDIOC_QUERYCTRL, qctrl)
        except OSError:
            break

        ctrl_id = qctrl.id
        if not (qctrl.flags & (V4L2_CTRL_FLAG_DISABLED | V4L2_CTRL_FLAG_READ_ONLY)):
            if qctrl.type in (V4L2_CTRL_TYPE_INTEGER, V4L2_CTRL_TYPE_BOOLEAN, V4L2_CTRL_TYPE_MENU):
                val = qctrl.default_value
                gctrl = _V4l2Control(id=ctrl_id)
                try:
                    fcntl.ioctl(fd, VIDIOC_G_CTRL, gctrl)
                    val = gctrl.value
                except OSError:
                    pass

                menu_items: Dict[int, str] = {}
                if qctrl.type == V4L2_CTRL_TYPE_MENU:
                    for idx in range(qctrl.minimum, qctrl.maximum + 1):
                        qmenu = _V4l2QueryMenu(id=ctrl_id, index=idx)
                        try:
                            fcntl.ioctl(fd, VIDIOC_QUERYMENU, qmenu)
                            menu_items[idx] = qmenu.name.decode("utf-8", errors="ignore").strip("\x00")
                        except OSError:
                            continue

                controls.append(
                    WebcamControl(
                        ctrl_id=ctrl_id,
                        ctrl_type=qctrl.type,
                        name=qctrl.name.decode("utf-8", errors="ignore").strip("\x00"),
                        minimum=qctrl.minimum,
                        maximum=qctrl.maximum,
                        step=max(1, qctrl.step),
                        default_value=qctrl.default_value,
                        value=val,
                        menu_items=menu_items,
                    )
                )

        qctrl = _V4l2QueryCtrl()
        qctrl.id = ctrl_id | V4L2_CTRL_FLAG_NEXT_CTRL

    return controls


def list_webcams() -> List[WebcamDevice]:
    webcams: List[WebcamDevice] = []
    for path in sorted(glob.glob("/dev/video*")):
        fd = None
        try:
            fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
            cap = _V4l2Capability()
            fcntl.ioctl(fd, VIDIOC_QUERYCAP, cap)
            caps = cap.device_caps if (cap.capabilities & V4L2_CAP_DEVICE_CAPS) else cap.capabilities
            if not (caps & V4L2_CAP_VIDEO_CAPTURE):
                continue

            controls = _read_controls(fd)
            raw_name = cap.card.decode("utf-8", errors="ignore").strip("\x00")
            webcams.append(
                WebcamDevice(
                    path=path,
                    name=raw_name,
                    raw_name=raw_name,
                    driver=cap.driver.decode("utf-8", errors="ignore").strip("\x00"),
                    bus_info=cap.bus_info.decode("utf-8", errors="ignore").strip("\x00"),
                    controls=controls,
                )
            )
        except OSError:
            continue
        finally:
            if fd is not None:
                os.close(fd)
    return webcams


def set_webcam_control(path: str, ctrl_id: int, value: int) -> None:
    fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    try:
        ctrl = _V4l2Control(id=ctrl_id, value=int(value))
        fcntl.ioctl(fd, VIDIOC_S_CTRL, ctrl)
    finally:
        os.close(fd)


def reset_webcam_defaults(cam: WebcamDevice) -> None:
    fd = os.open(cam.path, os.O_RDWR | os.O_NONBLOCK)
    try:
        for c in cam.controls:
            try:
                ctrl = _V4l2Control(id=c.ctrl_id, value=int(c.default_value))
                fcntl.ioctl(fd, VIDIOC_S_CTRL, ctrl)
                c.value = c.default_value
            except OSError:
                continue
    finally:
        os.close(fd)
