"""Página do Teclado Logitech G213 (silhueta com 5 zonas RGB ao vivo, identidade Capture)."""
from __future__ import annotations

from typing import Callable, List
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gdk, Gtk

from ..backends.g213_keyboard import (
    G213Keyboard,
    set_breathing,
    set_color_cycle,
    set_fixed_color,
    turn_off,
)
from .silhouettes import SvgPreview, svg_g213

PRESETS = [
    ("Menta", (45, 212, 167)),
    ("Azul G", (59, 130, 246)),
    ("Branco", (245, 245, 247)),
    ("Violeta", (168, 85, 247)),
    ("Âmbar", (245, 158, 11)),
    ("Coral", (244, 63, 94)),
]

UDEV_CMD = (
    "sudo cp /home/kassio/Dev/pessoal/logidock/data/udev/99-logidock-logitech.rules /etc/udev/rules.d/ "
    "&& sudo udevadm control --reload-rules && sudo udevadm trigger"
)


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _make_rgba(r: int, g: int, b: int) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red = r / 255.0
    rgba.green = g / 255.0
    rgba.blue = b / 255.0
    rgba.alpha = 1.0
    return rgba


class KeyboardPage(Gtk.Box):
    def __init__(self, kb: G213Keyboard, dark: bool, on_notify: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.kb = kb
        self._dark = dark
        self.on_notify = on_notify
        self._led_on = True
        self._zone_colors: List[tuple[int, int, int]] = [
            (45, 212, 167),
            (38, 186, 154),
            (32, 159, 142),
            (59, 130, 246),
            (99, 102, 241),
        ]

        self._build_hero()
        if not kb.writable:
            self._build_udev_banner()
        self._build_zones_card()
        self._build_global_effects_card()

    def _build_hero(self) -> None:
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        hero.add_css_class("cartao-hero")

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        titles.set_hexpand(True)

        title = Gtk.Label(label=self.kb.name, xalign=0)
        title.add_css_class("titulo-dispositivo")
        titles.append(title)

        subtitle = Gtk.Label(label=f"HID++ direto · 5 zonas RGB · {', '.join(self.kb.hidraw_paths)}", xalign=0)
        subtitle.add_css_class("subtitulo-discreto")
        titles.append(subtitle)
        top.append(titles)

        badge = Gtk.Label(label="Pronto" if self.kb.writable else "Regra udev pendente")
        badge.add_css_class("pill-accent" if self.kb.writable else "pill-chip")
        badge.set_valign(Gtk.Align.CENTER)
        top.append(badge)
        hero.append(top)

        stage = Gtk.Box()
        stage.add_css_class("stage-box")
        stage.set_halign(Gtk.Align.FILL)
        self._preview = SvgPreview(
            svg_g213(zone_colors=[_rgb_to_hex(c) for c in self._zone_colors], led_on=self._led_on, dark=self._dark),
            content_width=520,
            content_height=172,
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

    def _build_zones_card(self) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("cartao")

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(label="Zonas RGB (1 a 5)", xalign=0)
        lbl.add_css_class("titulo-secao")
        lbl.set_hexpand(True)
        head.append(lbl)

        apply_all = Gtk.Button(label="Aplicar 5 zonas")
        apply_all.add_css_class("acao-primaria")
        apply_all.connect("clicked", self._on_apply_all_zones)
        head.append(apply_all)
        card.append(head)

        zones_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        zones_row.set_homogeneous(True)
        self._zone_buttons: List[Gtk.ColorDialogButton] = []

        zone_short = ["Zona 1\nWASD", "Zona 2\nCentro-E", "Zona 3\nCentro-D", "Zona 4\nSetas", "Zona 5\nNumérico"]
        for idx, zlabel in enumerate(zone_short):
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

        card.append(zones_row)
        self.append(card)

    def _build_global_effects_card(self) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("cartao")

        lbl = Gtk.Label(label="Efeitos e Cores Rápidas", xalign=0)
        lbl.add_css_class("titulo-secao")
        card.append(lbl)

        # Quick color presets
        presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        presets_box.set_homogeneous(True)
        for name, rgb in PRESETS:
            b = Gtk.Button(label=name)
            b.add_css_class("pill-btn")
            b.connect("clicked", self._on_preset_clicked, rgb, name)
            presets_box.append(b)
        card.append(presets_box)

        # Speed & brightness
        sliders = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        sliders.set_margin_top(4)

        slbl = Gtk.Label(label="Velocidade")
        slbl.add_css_class("subtitulo-discreto")
        sliders.append(slbl)

        self._speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1000, 10000, 250)
        self._speed_scale.set_value(3500)
        self._speed_scale.set_hexpand(True)
        self._speed_scale.set_valign(Gtk.Align.CENTER)
        sliders.append(self._speed_scale)

        blbl = Gtk.Label(label="Brilho")
        blbl.add_css_class("subtitulo-discreto")
        sliders.append(blbl)

        self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
        self._bright_scale.set_value(100)
        self._bright_scale.set_hexpand(True)
        self._bright_scale.set_valign(Gtk.Align.CENTER)
        sliders.append(self._bright_scale)
        card.append(sliders)

        # Global effect buttons
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions.set_homogeneous(True)

        btn_fixed = Gtk.Button(label="Cor fixa (Z1)")
        btn_fixed.add_css_class("pill-btn")
        btn_fixed.connect("clicked", self._on_apply_fixed)
        actions.append(btn_fixed)

        btn_breathe = Gtk.Button(label="Respiração")
        btn_breathe.add_css_class("pill-btn")
        btn_breathe.connect("clicked", self._on_apply_breathing)
        actions.append(btn_breathe)

        btn_cycle = Gtk.Button(label="Ciclo RGB")
        btn_cycle.add_css_class("pill-btn")
        btn_cycle.connect("clicked", self._on_apply_cycle)
        actions.append(btn_cycle)

        btn_off = Gtk.Button(label="Desligar LEDs")
        btn_off.add_css_class("pill-btn")
        btn_off.connect("clicked", self._on_turn_off)
        actions.append(btn_off)

        card.append(actions)
        self.append(card)

    def _refresh_preview(self) -> None:
        self._preview.set_svg(
            svg_g213(
                zone_colors=[_rgb_to_hex(c) for c in self._zone_colors],
                led_on=self._led_on,
                dark=self._dark,
            )
        )

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        self._refresh_preview()

    def _on_copy_udev(self, _btn: Gtk.Button) -> None:
        display = Gdk.Display.get_default()
        if display:
            display.get_clipboard().set(UDEV_CMD)
            self.on_notify("Comando udev copiado para a área de transferência!")

    def _on_zone_color_picked(self, btn: Gtk.ColorDialogButton, _pspec, idx: int) -> None:
        rgba = btn.get_rgba()
        self._zone_colors[idx] = (int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255))
        self._led_on = True
        self._refresh_preview()

    def _on_preset_clicked(self, _btn: Gtk.Button, rgb: tuple[int, int, int], label: str) -> None:
        self._led_on = True
        for i, cbtn in enumerate(self._zone_buttons):
            self._zone_colors[i] = rgb
            cbtn.set_rgba(_make_rgba(*rgb))
        self._refresh_preview()
        try:
            set_fixed_color(self.kb, *rgb, zone=0)
            self.on_notify(f"Cor '{label}' aplicada no Logitech G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_all_zones(self, _btn: Gtk.Button) -> None:
        self._led_on = True
        self._refresh_preview()
        try:
            for idx, rgb in enumerate(self._zone_colors, start=1):
                set_fixed_color(self.kb, *rgb, zone=idx)
            self.on_notify("As 5 zonas do Logitech G213 foram aplicadas!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_fixed(self, _btn: Gtk.Button) -> None:
        self._led_on = True
        rgb = self._zone_colors[0]
        for i, cbtn in enumerate(self._zone_buttons):
            self._zone_colors[i] = rgb
            cbtn.set_rgba(_make_rgba(*rgb))
        self._refresh_preview()
        try:
            set_fixed_color(self.kb, *rgb, zone=0)
            self.on_notify("Cor fixa aplicada no Logitech G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_breathing(self, _btn: Gtk.Button) -> None:
        self._led_on = True
        self._refresh_preview()
        try:
            set_breathing(
                self.kb,
                *self._zone_colors[0],
                speed_ms=int(self._speed_scale.get_value()),
                brightness=int(self._bright_scale.get_value()),
            )
            self.on_notify("Efeito Respiração ativado no Logitech G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_cycle(self, _btn: Gtk.Button) -> None:
        self._led_on = True
        self._refresh_preview()
        try:
            set_color_cycle(
                self.kb,
                speed_ms=int(self._speed_scale.get_value()),
                brightness=int(self._bright_scale.get_value()),
            )
            self.on_notify("Ciclo RGB ativado no Logitech G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_turn_off(self, _btn: Gtk.Button) -> None:
        self._led_on = False
        self._refresh_preview()
        try:
            turn_off(self.kb)
            self.on_notify("LEDs do Logitech G213 desligados.")
        except Exception as exc:
            self.on_notify(str(exc))
