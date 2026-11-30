"""Página do Teclado Logitech G213 — silhueta 5 zonas RGB ao vivo e controle HID++ direto."""
from __future__ import annotations

import colorsys
import math
import time
from typing import Callable, Dict, List, Tuple

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gdk, GLib, Gtk

from ..backends.g213_keyboard import (
    G213Keyboard,
    set_breathing,
    set_color_cycle,
    set_fixed_color,
    turn_off,
)
from .silhouettes import SvgPreview, svg_g213

RGB = Tuple[int, int, int]

RGB_MODES: List[Tuple[str, str]] = [
    ("zones", "5 Zonas"),
    ("fixed", "Cor fixa"),
    ("cycle", "Ciclo de cores"),
    ("breathing", "Respiração"),
    ("off", "Desligado"),
]
MODE_LABELS: Dict[str, str] = dict(RGB_MODES)

ZONE_LABELS: List[str] = [
    "Zona 1\nLogo + Esq",
    "Zona 2\nCentro-E",
    "Zona 3\nCentro-D",
    "Zona 4\nSetas",
    "Zona 5\nNumérico",
]

ZONE_PRESETS: List[Tuple[str, List[RGB]]] = [
    ("Logitech", [(34, 184, 255), (14, 165, 233), (59, 130, 246), (99, 102, 241), (34, 211, 238)]),
    ("Arco-íris", [(0, 210, 255), (168, 85, 247), (244, 63, 94), (245, 158, 11), (45, 212, 167)]),
    ("Menta", [(45, 212, 167), (38, 186, 154), (32, 159, 142), (59, 130, 246), (99, 102, 241)]),
    ("Fogo", [(239, 68, 68), (249, 115, 22), (245, 158, 11), (250, 204, 21), (249, 115, 22)]),
    ("Neon", [(236, 72, 153), (168, 85, 247), (99, 102, 241), (34, 211, 238), (45, 212, 167)]),
]

QUICK_COLORS: List[Tuple[str, RGB]] = [
    ("Azul G", (34, 184, 255)),
    ("Menta", (45, 212, 167)),
    ("Vermelho", (239, 68, 68)),
    ("Roxo", (168, 85, 247)),
    ("Âmbar", (245, 158, 11)),
    ("Branco", (245, 245, 247)),
]

UDEV_CMD = (
    "sudo cp /home/kassio/Dev/pessoal/logidock/data/udev/99-logidock-logitech.rules /etc/udev/rules.d/ "
    "&& sudo udevadm control --reload-rules && sudo udevadm trigger"
)


def _rgb_to_hex(rgb: RGB) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _make_rgba(r: int, g: int, b: int) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red = r / 255.0
    rgba.green = g / 255.0
    rgba.blue = b / 255.0
    rgba.alpha = 1.0
    return rgba


def _rgba_to_rgb(rgba: Gdk.RGBA) -> RGB:
    return (
        max(0, min(255, int(round(rgba.red * 255)))),
        max(0, min(255, int(round(rgba.green * 255)))),
        max(0, min(255, int(round(rgba.blue * 255)))),
    )


class KeyboardPage(Gtk.Box):
    """Página de configuração do teclado Logitech G213 Prodigy."""

    def __init__(self, kb: G213Keyboard, dark: bool, on_notify: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.kb = kb
        self._dark = dark
        self.on_notify = on_notify

        self._mode: str = "zones"
        self._zone_colors: List[RGB] = list(ZONE_PRESETS[0][1])  # Logitech
        self._single_rgb: RGB = (34, 184, 255)
        self._brightness: int = 100
        self._speed_ms: int = 3500
        self._syncing_pickers: bool = False

        self._anim_source_id: int = 0
        self._anim_t0: float = time.monotonic()

        self._build_hero()
        if not kb.writable:
            self._build_udev_banner()
        self._build_rgb_card()

        self.connect("map", self._on_map)
        self.connect("unmap", self._on_unmap)
        self.connect("destroy", self._on_unmap)

    def _build_hero(self) -> None:
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        hero.add_css_class("cartao-hero")

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        titles.set_hexpand(True)

        title = Gtk.Label(label=self.kb.name or "Logitech G213", xalign=0)
        title.add_css_class("titulo-dispositivo")
        titles.append(title)

        paths_str = ", ".join(self.kb.hidraw_paths) if self.kb.hidraw_paths else "hidraw"
        subtitle = Gtk.Label(label=f"HID++ direto · 5 zonas RGB · {paths_str}", xalign=0)
        subtitle.add_css_class("subtitulo-discreto")
        titles.append(subtitle)
        top.append(titles)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        chips.set_valign(Gtk.Align.CENTER)

        status_badge = Gtk.Label(label="Pronto" if self.kb.writable else "Regra udev pendente")
        status_badge.add_css_class("pill-accent" if self.kb.writable else "pill-chip")
        chips.append(status_badge)

        self._mode_badge = Gtk.Label(label=MODE_LABELS[self._mode])
        self._mode_badge.add_css_class("pill-chip")
        chips.append(self._mode_badge)

        top.append(chips)
        hero.append(top)

        stage = Gtk.Box()
        stage.add_css_class("stage-box")
        stage.set_halign(Gtk.Align.FILL)
        self._preview = SvgPreview(
            svg_g213(
                zone_colors=[_rgb_to_hex(c) for c in self._zone_colors],
                led_on=True,
                dark=self._dark,
                brightness=self._brightness / 100.0,
            ),
            content_width=540,
            content_height=196,
        )
        self._preview.set_hexpand(True)
        stage.append(self._preview)
        hero.append(stage)

        self.append(hero)

    def _build_udev_banner(self) -> None:
        banner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        banner.add_css_class("aviso-banner")

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        vbox.set_hexpand(True)

        t = Gtk.Label(label="Permissão HID necessária para gravar no teclado", xalign=0)
        t.add_css_class("titulo-secao")
        vbox.append(t)

        desc = Gtk.Label(
            label="Instale a regra udev 1 vez para controlar o RGB do Logitech G213 sem root.",
            xalign=0,
        )
        desc.add_css_class("subtitulo-discreto")
        desc.set_wrap(True)
        vbox.append(desc)
        banner.append(vbox)

        copy_btn = Gtk.Button(label="Copiar comando")
        copy_btn.add_css_class("pill-btn")
        copy_btn.set_valign(Gtk.Align.CENTER)
        copy_btn.connect("clicked", self._on_copy_udev)
        banner.append(copy_btn)

        self.append(banner)

    def _build_rgb_card(self) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("cartao")

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(label="Iluminação RGB", xalign=0)
        lbl.add_css_class("titulo-secao")
        lbl.set_hexpand(True)
        head.append(lbl)

        apply_btn = Gtk.Button(label="Aplicar RGB")
        apply_btn.add_css_class("acao-primaria")
        apply_btn.connect("clicked", self._on_apply_rgb)
        head.append(apply_btn)
        card.append(head)

        # Mode selector row
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        mode_box.set_homogeneous(True)
        self._mode_buttons: List[Tuple[str, Gtk.Button]] = []
        for mode_id, label in RGB_MODES:
            btn = Gtk.Button(label=label)
            btn.add_css_class("pill-btn")
            if mode_id == self._mode:
                btn.add_css_class("ativo")
            btn.connect("clicked", self._on_mode_clicked, mode_id)
            mode_box.append(btn)
            self._mode_buttons.append((mode_id, btn))
        card.append(mode_box)

        # Contextual 5 Zonas container
        self._zones_section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._zones_section.set_margin_top(2)

        zones_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        zones_row.set_homogeneous(True)
        self._zone_buttons: List[Gtk.ColorDialogButton] = []
        for idx, zlabel in enumerate(ZONE_LABELS):
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            col.set_halign(Gtk.Align.CENTER)

            cbtn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
            cbtn.set_rgba(_make_rgba(*self._zone_colors[idx]))
            cbtn.set_halign(Gtk.Align.CENTER)
            cbtn.connect("notify::rgba", self._on_zone_color_picked, idx)
            self._zone_buttons.append(cbtn)
            col.append(cbtn)

            zlbl = Gtk.Label(label=zlabel)
            zlbl.set_justify(Gtk.Justification.CENTER)
            zlbl.add_css_class("subtitulo-discreto")
            col.append(zlbl)

            zones_row.append(col)
        self._zones_section.append(zones_row)

        presets_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        presets_row.set_homogeneous(True)
        for name, palette in ZONE_PRESETS:
            pbtn = Gtk.Button(label=name)
            pbtn.add_css_class("pill-btn")
            pbtn.connect("clicked", self._on_zone_preset_clicked, palette, name)
            presets_row.append(pbtn)
        self._zones_section.append(presets_row)
        card.append(self._zones_section)

        # Contextual Single Color container (Cor fixa & Respiração)
        self._single_color_section = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._single_color_section.set_margin_top(2)

        clbl = Gtk.Label(label="Cor")
        clbl.add_css_class("subtitulo-discreto")
        clbl.set_size_request(76, -1)
        clbl.set_xalign(0)
        self._single_color_section.append(clbl)

        self._single_color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
        self._single_color_btn.set_rgba(_make_rgba(*self._single_rgb))
        self._single_color_btn.set_valign(Gtk.Align.CENTER)
        self._single_color_btn.connect("notify::rgba", self._on_single_color_changed)
        self._single_color_section.append(self._single_color_btn)

        self._single_hex_lbl = Gtk.Label(label=_rgb_to_hex(self._single_rgb).upper(), xalign=0)
        self._single_hex_lbl.add_css_class("pill-chip")
        self._single_hex_lbl.set_valign(Gtk.Align.CENTER)
        self._single_color_section.append(self._single_hex_lbl)

        swatches = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        swatches.set_hexpand(True)
        swatches.set_homogeneous(True)
        for label, rgb in QUICK_COLORS:
            qbtn = Gtk.Button(label=label)
            qbtn.add_css_class("pill-btn")
            qbtn.connect("clicked", self._on_quick_color_clicked, rgb)
            swatches.append(qbtn)
        self._single_color_section.append(swatches)
        card.append(self._single_color_section)

        # Brightness row (all modes except off)
        self._bright_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        blbl = Gtk.Label(label="Brilho")
        blbl.add_css_class("subtitulo-discreto")
        blbl.set_size_request(76, -1)
        blbl.set_xalign(0)
        self._bright_row.append(blbl)

        self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
        self._bright_scale.set_value(self._brightness)
        self._bright_scale.set_hexpand(True)
        self._bright_scale.set_valign(Gtk.Align.CENTER)
        self._bright_scale.connect("value-changed", self._on_bright_changed)
        self._bright_row.append(self._bright_scale)

        self._bright_val = Gtk.Label(label=f"{self._brightness}%", xalign=1)
        self._bright_val.add_css_class("valor-num")
        self._bright_row.append(self._bright_val)
        card.append(self._bright_row)

        # Speed row (cycle & breathing only)
        self._speed_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        slbl = Gtk.Label(label="Velocidade")
        slbl.add_css_class("subtitulo-discreto")
        slbl.set_size_request(76, -1)
        slbl.set_xalign(0)
        self._speed_row.append(slbl)

        self._speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1000, 10000, 250)
        self._speed_scale.set_value(self._speed_ms)
        self._speed_scale.set_hexpand(True)
        self._speed_scale.set_valign(Gtk.Align.CENTER)
        self._speed_scale.connect("value-changed", self._on_speed_changed)
        self._speed_row.append(self._speed_scale)

        self._speed_val = Gtk.Label(label=f"{self._speed_ms / 1000.0:.1f}s", xalign=1)
        self._speed_val.add_css_class("valor-num")
        self._speed_row.append(self._speed_val)
        card.append(self._speed_row)

        self.append(card)
        self._sync_rgb_visibility()

    def _sync_rgb_visibility(self) -> None:
        self._zones_section.set_visible(self._mode == "zones")
        self._single_color_section.set_visible(self._mode in ("fixed", "breathing"))
        self._bright_row.set_visible(self._mode != "off")
        self._speed_row.set_visible(self._mode in ("cycle", "breathing"))

    def _start_or_stop_animation(self) -> None:
        if self._anim_source_id:
            GLib.source_remove(self._anim_source_id)
            self._anim_source_id = 0

        if self.get_mapped() and self._mode in ("cycle", "breathing"):
            self._anim_t0 = time.monotonic()
            self._anim_source_id = GLib.timeout_add(75, self._on_anim_tick)
        else:
            self._render_static_preview()

    def _render_static_preview(self) -> None:
        bright_level = max(0.0, min(1.0, self._brightness / 100.0))
        if self._mode == "fixed":
            c_hex = _rgb_to_hex(self._single_rgb)
            zones = [c_hex] * 5
            led_on = True
        elif self._mode == "breathing":
            c_hex = _rgb_to_hex(self._single_rgb)
            zones = [c_hex] * 5
            led_on = True
        elif self._mode == "off":
            zones = [_rgb_to_hex(c) for c in self._zone_colors]
            led_on = False
        else:
            zones = [_rgb_to_hex(c) for c in self._zone_colors]
            led_on = True

        self._preview.set_svg(
            svg_g213(
                zone_colors=zones,
                led_on=led_on,
                dark=self._dark,
                brightness=bright_level,
            )
        )

    def _on_anim_tick(self) -> bool:
        if not self.get_mapped() or self._mode not in ("cycle", "breathing"):
            self._anim_source_id = 0
            return False

        elapsed_ms = (time.monotonic() - self._anim_t0) * 1000.0
        period = max(800.0, float(self._speed_ms))
        phase = (elapsed_ms % period) / period
        bright_level = max(0.05, min(1.0, self._brightness / 100.0))

        if self._mode == "cycle":
            zone_hexes: List[str] = []
            for i in range(5):
                hue = (phase + i * 0.14) % 1.0
                r_f, g_f, b_f = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
                zone_hexes.append(_rgb_to_hex((int(r_f * 255), int(g_f * 255), int(b_f * 255))))
            self._preview.set_svg(
                svg_g213(
                    zone_colors=zone_hexes,
                    led_on=True,
                    dark=self._dark,
                    brightness=bright_level,
                )
            )
        elif self._mode == "breathing":
            wave = 0.5 - 0.5 * math.cos(phase * 2.0 * math.pi)
            cur_bright = (0.12 + 0.88 * wave) * bright_level
            c_hex = _rgb_to_hex(self._single_rgb)
            self._preview.set_svg(
                svg_g213(
                    zone_colors=[c_hex] * 5,
                    led_on=True,
                    dark=self._dark,
                    brightness=cur_bright,
                )
            )
        return True

    def _on_map(self, _w) -> None:
        self._start_or_stop_animation()

    def _on_unmap(self, _w) -> None:
        if self._anim_source_id:
            GLib.source_remove(self._anim_source_id)
            self._anim_source_id = 0

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        if self.get_mapped() and self._mode in ("cycle", "breathing"):
            self._on_anim_tick()
        else:
            self._render_static_preview()

    # --- UI callbacks ---

    def _on_copy_udev(self, _btn: Gtk.Button) -> None:
        display = Gdk.Display.get_default()
        if display:
            display.get_clipboard().set(UDEV_CMD)
            self.on_notify("Comando udev copiado para a área de transferência!")

    def _on_mode_clicked(self, _btn: Gtk.Button, mode_id: str) -> None:
        self._mode = mode_id
        for m, b in self._mode_buttons:
            if m == mode_id:
                b.add_css_class("ativo")
            else:
                b.remove_css_class("ativo")
        self._mode_badge.set_label(MODE_LABELS[mode_id])
        self._sync_rgb_visibility()
        self._start_or_stop_animation()

    def _on_zone_color_picked(self, btn: Gtk.ColorDialogButton, _pspec, idx: int) -> None:
        if self._syncing_pickers:
            return
        self._zone_colors[idx] = _rgba_to_rgb(btn.get_rgba())
        if self._mode == "zones":
            self._render_static_preview()

    def _on_zone_preset_clicked(self, _btn: Gtk.Button, palette: List[RGB], _name: str) -> None:
        self._syncing_pickers = True
        try:
            for i, rgb in enumerate(palette):
                self._zone_colors[i] = rgb
                self._zone_buttons[i].set_rgba(_make_rgba(*rgb))
        finally:
            self._syncing_pickers = False
        if self._mode == "zones":
            self._render_static_preview()

    def _on_single_color_changed(self, btn: Gtk.ColorDialogButton, _pspec) -> None:
        if self._syncing_pickers:
            return
        self._single_rgb = _rgba_to_rgb(btn.get_rgba())
        self._single_hex_lbl.set_label(_rgb_to_hex(self._single_rgb).upper())
        if self._mode == "fixed":
            self._render_static_preview()

    def _on_quick_color_clicked(self, _btn: Gtk.Button, rgb: RGB) -> None:
        self._single_rgb = rgb
        self._single_hex_lbl.set_label(_rgb_to_hex(rgb).upper())
        self._syncing_pickers = True
        try:
            self._single_color_btn.set_rgba(_make_rgba(*rgb))
        finally:
            self._syncing_pickers = False
        if self._mode == "fixed":
            self._render_static_preview()

    def _on_bright_changed(self, scale: Gtk.Scale) -> None:
        self._brightness = int(round(scale.get_value()))
        self._bright_val.set_label(f"{self._brightness}%")
        if self._mode in ("zones", "fixed"):
            self._render_static_preview()

    def _on_speed_changed(self, scale: Gtk.Scale) -> None:
        self._speed_ms = int(round(scale.get_value()))
        self._speed_val.set_label(f"{self._speed_ms / 1000.0:.1f}s")

    def _on_apply_rgb(self, _btn: Gtk.Button) -> None:
        br = self._brightness
        speed_ms = self._speed_ms
        try:
            if self._mode == "zones":
                for idx, rgb in enumerate(self._zone_colors, start=1):
                    set_fixed_color(self.kb, *rgb, zone=idx, brightness=br)
                msg = f"5 zonas ({br}% brilho) aplicadas no Logitech G213!"
            elif self._mode == "fixed":
                set_fixed_color(self.kb, *self._single_rgb, zone=0, brightness=br)
                msg = f"Cor fixa {_rgb_to_hex(self._single_rgb).upper()} ({br}% brilho) aplicada!"
            elif self._mode == "cycle":
                set_color_cycle(self.kb, speed_ms=speed_ms, brightness=br)
                msg = f"Ciclo de cores ({speed_ms / 1000.0:.1f}s · {br}% brilho) ativado!"
            elif self._mode == "breathing":
                set_breathing(self.kb, *self._single_rgb, speed_ms=speed_ms, brightness=br)
                msg = (
                    f"Respiração {_rgb_to_hex(self._single_rgb).upper()} "
                    f"({speed_ms / 1000.0:.1f}s · {br}%) ativada!"
                )
            else:
                turn_off(self.kb)
                msg = "LEDs do Logitech G213 desligados."
            self.on_notify(msg)
        except (PermissionError, OSError) as exc:
            self.on_notify(str(exc))
