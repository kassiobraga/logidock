"""Backend de mouse via D-Bus org.freedesktop.ratbag1 (libratbag / ratbagd)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple
from gi.repository import Gio, GLib

RATBAG_BUS = "org.freedesktop.ratbag1"
RATBAG_PATH = "/org/freedesktop/ratbag1"

LED_MODE_NAMES = {
    0: "Desligado",
    1: "Cor fixa",
    2: "Ciclo de cores",
    3: "Respiração",
}


@dataclass
class ResolutionInfo:
    path: str
    index: int
    dpi: int
    available_dpis: List[int]
    is_active: bool
    is_default: bool


@dataclass
class LedInfo:
    path: str
    index: int
    mode: int
    available_modes: List[int]
    color: Tuple[int, int, int]
    brightness: int
    duration: int


@dataclass
class MouseDevice:
    path: str
    name: str
    model: str
    profile_path: str
    report_rate: int
    available_report_rates: List[int]
    resolutions: List[ResolutionInfo] = field(default_factory=list)
    leds: List[LedInfo] = field(default_factory=list)
    button_count: int = 0
    raw_name: str = ""


def _get_props(bus: Gio.DBusConnection, path: str, iface: str) -> dict:
    proxy = Gio.DBusProxy.new_sync(
        bus,
        Gio.DBusProxyFlags.NONE,
        None,
        RATBAG_BUS,
        path,
        "org.freedesktop.DBus.Properties",
        None,
    )
    res = proxy.call_sync("GetAll", GLib.Variant("(s)", (iface,)), Gio.DBusCallFlags.NONE, 3000, None)
    return res.unpack()[0]


def _set_prop(bus: Gio.DBusConnection, path: str, iface: str, prop: str, variant: GLib.Variant) -> None:
    proxy = Gio.DBusProxy.new_sync(
        bus,
        Gio.DBusProxyFlags.NONE,
        None,
        RATBAG_BUS,
        path,
        "org.freedesktop.DBus.Properties",
        None,
    )
    proxy.call_sync(
        "Set",
        GLib.Variant("(ssv)", (iface, prop, variant)),
        Gio.DBusCallFlags.NONE,
        3000,
        None,
    )


def _call_method(bus: Gio.DBusConnection, path: str, iface: str, method: str, params: GLib.Variant | None = None):
    proxy = Gio.DBusProxy.new_sync(
        bus,
        Gio.DBusProxyFlags.NONE,
        None,
        RATBAG_BUS,
        path,
        iface,
        None,
    )
    return proxy.call_sync(method, params, Gio.DBusCallFlags.NONE, 5000, None)


def list_ratbag_mice() -> List[MouseDevice]:
    mice: List[MouseDevice] = []
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        mgr = _get_props(bus, RATBAG_PATH, "org.freedesktop.ratbag1.Manager")
        dev_paths = mgr.get("Devices", [])
    except Exception:
        return mice

    for dev_path in dev_paths:
        try:
            dprops = _get_props(bus, dev_path, "org.freedesktop.ratbag1.Device")
            profiles = dprops.get("Profiles", [])
            if not profiles:
                continue

            active_prof_path = profiles[0]
            active_pprops = _get_props(bus, active_prof_path, "org.freedesktop.ratbag1.Profile")
            for p_path in profiles:
                pp = _get_props(bus, p_path, "org.freedesktop.ratbag1.Profile")
                if pp.get("IsActive", False):
                    active_prof_path = p_path
                    active_pprops = pp
                    break

            resolutions: List[ResolutionInfo] = []
            for r_path in active_pprops.get("Resolutions", []):
                rp = _get_props(bus, r_path, "org.freedesktop.ratbag1.Resolution")
                raw_res = rp.get("Resolution", 800)
                dpi = int(raw_res[0]) if isinstance(raw_res, (tuple, list)) else int(raw_res)
                avail = [int(x) for x in rp.get("Resolutions", [])]
                resolutions.append(
                    ResolutionInfo(
                        path=r_path,
                        index=int(rp.get("Index", len(resolutions))),
                        dpi=dpi,
                        available_dpis=avail,
                        is_active=bool(rp.get("IsActive", False)),
                        is_default=bool(rp.get("IsDefault", False)),
                    )
                )

            leds: List[LedInfo] = []
            for l_path in active_pprops.get("Leds", []):
                lp = _get_props(bus, l_path, "org.freedesktop.ratbag1.Led")
                col = lp.get("Color", (0, 229, 255))
                leds.append(
                    LedInfo(
                        path=l_path,
                        index=int(lp.get("Index", len(leds))),
                        mode=int(lp.get("Mode", 0)),
                        available_modes=[int(m) for m in lp.get("Modes", [0, 1, 2, 3])],
                        color=(int(col[0]), int(col[1]), int(col[2])),
                        brightness=int(lp.get("Brightness", 128)),
                        duration=int(lp.get("EffectDuration", 3000)),
                    )
                )

            raw_name = str(dprops.get("Name", "Mouse Logitech"))
            mice.append(
                MouseDevice(
                    path=dev_path,
                    name=raw_name,
                    raw_name=raw_name,
                    model=str(dprops.get("Model", "")),
                    profile_path=active_prof_path,
                    report_rate=int(active_pprops.get("ReportRate", 1000)),
                    available_report_rates=[int(r) for r in active_pprops.get("ReportRates", [125, 250, 500, 1000])],
                    resolutions=resolutions,
                    leds=leds,
                    button_count=len(active_pprops.get("Buttons", [])),
                )
            )
        except Exception:
            continue

    return mice


def commit_device(dev_path: str) -> None:
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    _call_method(bus, dev_path, "org.freedesktop.ratbag1.Device", "Commit")


def set_active_resolution(dev_path: str, res_path: str) -> None:
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    _call_method(bus, res_path, "org.freedesktop.ratbag1.Resolution", "SetActive")
    _call_method(bus, res_path, "org.freedesktop.ratbag1.Resolution", "SetDefault")
    commit_device(dev_path)


def set_resolution_dpi(dev_path: str, res_path: str, dpi: int) -> None:
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    rp = _get_props(bus, res_path, "org.freedesktop.ratbag1.Resolution")
    raw = rp.get("Resolution", 800)
    if isinstance(raw, (tuple, list)):
        val = GLib.Variant("(uu)", (int(dpi), int(dpi)))
    else:
        val = GLib.Variant("u", int(dpi))
    _set_prop(bus, res_path, "org.freedesktop.ratbag1.Resolution", "Resolution", val)
    commit_device(dev_path)


def set_report_rate(dev_path: str, profile_path: str, rate: int) -> None:
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    _set_prop(bus, profile_path, "org.freedesktop.ratbag1.Profile", "ReportRate", GLib.Variant("u", int(rate)))
    commit_device(dev_path)


def set_led(
    dev_path: str,
    led_path: str,
    mode: int,
    color: Tuple[int, int, int],
    brightness: int,
    duration: int = 3000,
) -> None:
    """Aplica modo/cor/brilho/velocidade no LED do mouse via ratbagd.

    No protocolo HID++ (ex: G102), o modo Cor fixa (mode=1) usa os bytes RGB
    diretamente sem aplicar o campo Brightness do efeito. Por isso escalamos
    o RGB pelo brilho no modo 1 para que o controle de brilho funcione de verdade.
    """
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    mode = int(mode)
    brightness = max(0, min(255, int(brightness)))
    duration = max(500, min(20000, int(duration)))

    _set_prop(bus, led_path, "org.freedesktop.ratbag1.Led", "Mode", GLib.Variant("u", mode))

    if mode == 1:
        factor = brightness / 255.0
        scaled = (
            max(0, min(255, int(round(color[0] * factor)))),
            max(0, min(255, int(round(color[1] * factor)))),
            max(0, min(255, int(round(color[2] * factor)))),
        )
        _set_prop(
            bus,
            led_path,
            "org.freedesktop.ratbag1.Led",
            "Color",
            GLib.Variant("(uuu)", scaled),
        )
    elif mode == 2:
        _set_prop(bus, led_path, "org.freedesktop.ratbag1.Led", "Brightness", GLib.Variant("u", brightness))
        _set_prop(bus, led_path, "org.freedesktop.ratbag1.Led", "EffectDuration", GLib.Variant("u", duration))
    elif mode == 3:
        _set_prop(
            bus,
            led_path,
            "org.freedesktop.ratbag1.Led",
            "Color",
            GLib.Variant("(uuu)", (int(color[0]), int(color[1]), int(color[2]))),
        )
        _set_prop(bus, led_path, "org.freedesktop.ratbag1.Led", "Brightness", GLib.Variant("u", brightness))
        _set_prop(bus, led_path, "org.freedesktop.ratbag1.Led", "EffectDuration", GLib.Variant("u", duration))

    commit_device(dev_path)
