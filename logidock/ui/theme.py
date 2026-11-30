"""Sistema de tema da família Capture para o LogiDock (paletas Escuro e Claro)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

ESCURO: Dict[str, str] = {
    "surface": "#1C1C1E",
    "raised": "#242426",
    "canvas": "#141416",
    "text": "#ECECEE",
    "accent": "#22B8FF",
    "accent_fg": "#041E2B",
    "edge": "rgba(255, 255, 255, 0.10)",
    "edge_strong": "rgba(255, 255, 255, 0.16)",
    "danger": "#EF4444",
}

CLARO: Dict[str, str] = {
    "surface": "#F7F7F8",
    "raised": "#FFFFFF",
    "canvas": "#EDEDEF",
    "text": "#1C1C1E",
    "accent": "#0284C7",
    "accent_fg": "#FFFFFF",
    "edge": "rgba(28, 28, 30, 0.10)",
    "edge_strong": "rgba(28, 28, 30, 0.18)",
    "danger": "#EF4444",
}

_PROVIDER: Optional[Gtk.CssProvider] = None


def _prefs_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(config_home) / "logidock" / "prefs.json"


def load_dark_pref() -> bool:
    """Carrega a preferência de tema escuro de ~/.config/logidock/prefs.json."""
    path = _prefs_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "dark" in data:
            return bool(data["dark"])
    except (OSError, json.JSONDecodeError, TypeError):
        pass
    return True


def save_dark_pref(dark: bool) -> None:
    """Persiste a preferência de tema escuro em ~/.config/logidock/prefs.json."""
    path = _prefs_path()
    data: dict = {}
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            data = existing
    except (OSError, json.JSONDecodeError, TypeError):
        pass
    data["dark"] = bool(dark)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def build_css(dark: bool = True) -> str:
    """Gera a folha de estilos GTK4 para a paleta selecionada."""
    p = ESCURO if dark else CLARO
    return f"""
@define-color ld_surface {p["surface"]};
@define-color ld_raised {p["raised"]};
@define-color ld_canvas {p["canvas"]};
@define-color ld_text {p["text"]};
@define-color ld_accent {p["accent"]};
@define-color ld_accent_fg {p["accent_fg"]};
@define-color ld_edge {p["edge"]};
@define-color ld_edge_strong {p["edge_strong"]};
@define-color ld_danger {p["danger"]};
@define-color accent_color @ld_accent;
@define-color accent_bg_color @ld_accent;
@define-color accent_fg_color @ld_accent_fg;

window,
.background {{
    background-color: @ld_canvas;
    color: @ld_text;
}}

headerbar {{
    min-height: 48px;
    background: @ld_surface;
    border-bottom: 1px solid @ld_edge;
    box-shadow: none;
}}

.titulo-app {{
    font-size: 16px;
    font-weight: 800;
    letter-spacing: -0.01em;
    color: @ld_text;
}}

.titulo-app-accent {{
    font-size: 16px;
    font-weight: 800;
    color: @ld_accent;
    letter-spacing: -0.01em;
}}

.sidebar-panel {{
    background-color: @ld_surface;
    border-right: 1px solid @ld_edge;
}}

listbox.device-nav {{
    background-color: transparent;
    background-image: none;
    padding: 4px 0;
}}

listbox.device-nav > row {{
    background-color: transparent;
    border-radius: 10px;
    margin: 3px 10px;
    padding: 9px 10px;
    border: 1px solid transparent;
    transition: background-color 140ms ease, border-color 140ms ease;
}}

listbox.device-nav > row:hover {{
    background-color: alpha(@ld_text, 0.06);
}}

listbox.device-nav > row:selected,
listbox.device-nav > row:selected:focus,
listbox.device-nav > row:selected:backdrop {{
    background-color: alpha(@ld_accent, 0.14);
    border: 1px solid alpha(@ld_accent, 0.34);
    color: @ld_text;
}}

listbox.device-nav > row:selected:hover {{
    background-color: alpha(@ld_accent, 0.18);
    border: 1px solid alpha(@ld_accent, 0.42);
}}

.cartao {{
    background: @ld_raised;
    border: 1px solid @ld_edge;
    border-radius: 12px;
    padding: 14px 18px;
}}

.cartao-hero {{
    background: @ld_raised;
    border: 1px solid @ld_edge;
    border-radius: 12px;
    padding: 15px 20px;
}}

.stage-box {{
    background: @ld_canvas;
    border: 1px solid @ld_edge;
    border-radius: 10px;
    padding: 12px;
}}

.titulo-secao {{
    font-weight: 700;
    font-size: 0.95em;
    color: @ld_text;
}}

.titulo-dispositivo {{
    font-weight: 700;
    font-size: 1.35em;
    letter-spacing: -0.2px;
    color: @ld_text;
}}

.subtitulo-discreto {{
    font-size: 0.85em;
    color: alpha(@ld_text, 0.62);
}}

.pill-chip {{
    background: alpha(@ld_text, 0.06);
    border: 1px solid @ld_edge;
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 0.80em;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: @ld_text;
}}

.pill-accent {{
    background: alpha(@ld_accent, 0.15);
    border: 1px solid alpha(@ld_accent, 0.30);
    color: @ld_accent;
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 0.80em;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
}}

button.acao-primaria {{
    background: @ld_accent;
    color: @ld_accent_fg;
    font-weight: 700;
    border-radius: 10px;
    padding: 6px 16px;
    min-height: 34px;
    border: none;
    box-shadow: none;
}}

button.acao-primaria:hover {{
    background: shade(@ld_accent, 1.08);
}}

button.acao-primaria:active {{
    background: shade(@ld_accent, 0.94);
}}

button.pill-btn {{
    background: alpha(@ld_text, 0.05);
    border: 1px solid @ld_edge;
    border-radius: 9px;
    padding: 6px 12px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: @ld_text;
    box-shadow: none;
}}

button.pill-btn:hover {{
    background: alpha(@ld_text, 0.10);
    border-color: @ld_edge_strong;
}}

button.pill-btn:checked,
button.pill-btn.ativo {{
    background: alpha(@ld_accent, 0.18);
    border-color: alpha(@ld_accent, 0.55);
    color: @ld_accent;
}}

.valor-num {{
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    min-width: 48px;
    color: @ld_text;
}}

.aviso-banner {{
    background: alpha(@ld_accent, 0.10);
    border: 1px solid alpha(@ld_accent, 0.28);
    border-radius: 10px;
    padding: 12px 14px;
    color: @ld_text;
}}

scale trough {{
    background: alpha(@ld_text, 0.12);
    border-radius: 999px;
    min-height: 6px;
    border: none;
}}

scale highlight {{
    background: @ld_accent;
    border-radius: 999px;
}}

scale slider {{
    background: @ld_text;
    border: 2px solid @ld_accent;
    border-radius: 999px;
    min-width: 16px;
    min-height: 16px;
    box-shadow: none;
}}

switch {{
    background: alpha(@ld_text, 0.16);
    border: 1px solid @ld_edge;
    border-radius: 999px;
}}

switch:checked {{
    background: @ld_accent;
    border-color: @ld_accent;
}}

switch slider {{
    background: #FFFFFF;
    border-radius: 999px;
    box-shadow: none;
}}
"""


def apply_theme(dark: bool = True) -> None:
    """Aplica o esquema de cores e o CSS Capture-family na tela padrão."""
    global _PROVIDER

    style_mgr = Adw.StyleManager.get_default()
    style_mgr.set_color_scheme(
        Adw.ColorScheme.FORCE_DARK if dark else Adw.ColorScheme.FORCE_LIGHT
    )

    display = Gdk.Display.get_default()
    if display is None:
        return

    if _PROVIDER is not None:
        Gtk.StyleContext.remove_provider_for_display(display, _PROVIDER)

    provider = Gtk.CssProvider()
    provider.load_from_string(build_css(dark))
    Gtk.StyleContext.add_provider_for_display(
        display,
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )
    _PROVIDER = provider
