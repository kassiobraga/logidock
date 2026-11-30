"""Página de controle RGB do Teclado Logitech G213 Prodigy."""
from __future__ import annotations

from typing import Callable, List
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from ..backends.g213_keyboard import (
    G213Keyboard,
    set_breathing,
    set_color_cycle,
    set_fixed_color,
    turn_off,
)

PRESETS = [
    ("Ciano Logi", (0, 229, 255)),
    ("Azul G", (37, 99, 235)),
    ("Branco Puro", (255, 255, 255)),
    ("Roxo Neon", (168, 85, 247)),
    ("Verde Matrix", (34, 197, 94)),
    ("Laranja Quente", (249, 115, 22)),
]

ZONE_NAMES = [
    "Zona 1 — Esquerda (ESC / Tab / WASD)",
    "Zona 2 — Centro-esquerda",
    "Zona 3 — Centro-direita",
    "Zona 4 — Setas / Navegação",
    "Zona 5 — Teclado numérico",
]


def _make_rgba(r: int, g: int, b: int) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red = r / 255.0
    rgba.green = g / 255.0
    rgba.blue = b / 255.0
    rgba.alpha = 1.0
    return rgba


class KeyboardPage(Adw.PreferencesPage):
    def __init__(self, kb: G213Keyboard, on_notify: Callable[[str], None]):
        super().__init__()
        self.kb = kb
        self.on_notify = on_notify

        # Hero
        hero_group = Adw.PreferencesGroup()
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hero.add_css_class("device-hero")

        icon = Gtk.Image.new_from_icon_name("input-keyboard-symbolic")
        icon.set_pixel_size(44)
        hero.append(icon)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        text_box.set_hexpand(True)
        title = Gtk.Label(label=kb.name, xalign=0)
        title.add_css_class("device-title")
        subtitle = Gtk.Label(
            label=f"HID++ direto  •  {', '.join(kb.hidraw_paths)}",
            xalign=0,
        )
        subtitle.add_css_class("device-subtitle")
        text_box.append(title)
        text_box.append(subtitle)
        hero.append(text_box)

        badge = Gtk.Label(label="Pronto" if kb.writable else "Precisa regra udev")
        badge.add_css_class("pill-badge")
        badge.set_valign(Gtk.Align.CENTER)
        hero.append(badge)
        hero_group.add(hero)
        self.add(hero_group)

        if not kb.writable:
            perm_group = Adw.PreferencesGroup(
                title="Permissão de escrita necessária",
                description="O kernel restringe /dev/hidraw* ao root. Rode este comando 1 vez no terminal para liberar o controle do G213 sem root:",
            )
            cmd_row = Adw.ActionRow(title="Instalar regra udev do LogiDock")
            cmd_row.set_use_markup(False)
            cmd_row.set_subtitle(
                "sudo cp data/udev/99-logidock-logitech.rules /etc/udev/rules.d/ && sudo udevadm control --reload-rules && sudo udevadm trigger"
            )
            perm_group.add(cmd_row)
            self.add(perm_group)

        # Quick Effects Group
        fx_group = Adw.PreferencesGroup(title="Modo Global de Iluminação")

        color_row = Adw.ActionRow(title="Cor principal", subtitle="Aplicada no teclado inteiro ou no efeito Respiração")
        self._main_color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
        self._main_color_btn.set_rgba(_make_rgba(0, 229, 255))
        self._main_color_btn.set_valign(Gtk.Align.CENTER)
        color_row.add_suffix(self._main_color_btn)
        fx_group.add(color_row)

        speed_row = Adw.ActionRow(title="Velocidade do efeito (ms)", subtitle="Menor = mais rápido")
        self._speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1000, 10000, 250)
        self._speed_scale.set_value(3500)
        self._speed_scale.set_size_request(180, -1)
        self._speed_scale.set_valign(Gtk.Align.CENTER)
        speed_row.add_suffix(self._speed_scale)
        fx_group.add(speed_row)

        bright_row = Adw.ActionRow(title="Brilho dos efeitos (%)")
        self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
        self._bright_scale.set_value(100)
        self._bright_scale.set_size_request(180, -1)
        self._bright_scale.set_valign(Gtk.Align.CENTER)
        bright_row.add_suffix(self._bright_scale)
        fx_group.add(bright_row)

        actions_row = Adw.ActionRow(title="Aplicar modo")
        btn_box = Gtk.Box(spacing=8)
        btn_box.set_valign(Gtk.Align.CENTER)

        btn_fixed = Gtk.Button(label="Cor fixa")
        btn_fixed.add_css_class("suggested-action")
        btn_fixed.connect("clicked", self._on_apply_fixed)
        btn_box.append(btn_fixed)

        btn_breathe = Gtk.Button(label="Respiração")
        btn_breathe.connect("clicked", self._on_apply_breathing)
        btn_box.append(btn_breathe)

        btn_cycle = Gtk.Button(label="Ciclo RGB")
        btn_cycle.connect("clicked", self._on_apply_cycle)
        btn_box.append(btn_cycle)

        btn_off = Gtk.Button(label="Desligar")
        btn_off.connect("clicked", self._on_turn_off)
        btn_box.append(btn_off)

        actions_row.add_suffix(btn_box)
        fx_group.add(actions_row)
        self.add(fx_group)

        # Quick color presets
        preset_group = Adw.PreferencesGroup(title="Cores rápidas")
        preset_row = Adw.ActionRow(title="Clique para aplicar imediatamente")
        pbox = Gtk.Box(spacing=6)
        pbox.set_valign(Gtk.Align.CENTER)
        for label, rgb in PRESETS:
            b = Gtk.Button(label=label)
            b.connect("clicked", self._on_preset_clicked, rgb, label)
            pbox.append(b)
        preset_row.add_suffix(pbox)
        preset_group.add(preset_row)
        self.add(preset_group)

        # 5-Zone Group
        zone_group = Adw.PreferencesGroup(
            title="Iluminação por Zona (5 zonas)",
            description="Personalize cada região do G213 Prodigy separadamente.",
        )
        self._zone_buttons: List[Gtk.ColorDialogButton] = []
        default_zones = [
            (0, 229, 255),
            (59, 130, 246),
            (99, 102, 241),
            (168, 85, 247),
            (236, 72, 153),
        ]
        for idx, zname in enumerate(ZONE_NAMES, start=1):
            zrow = Adw.ActionRow(title=zname)
            cbtn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
            cbtn.set_rgba(_make_rgba(*default_zones[idx - 1]))
            cbtn.set_valign(Gtk.Align.CENTER)
            self._zone_buttons.append(cbtn)
            zrow.add_suffix(cbtn)

            apply_z = Gtk.Button(label="Aplicar")
            apply_z.set_valign(Gtk.Align.CENTER)
            apply_z.connect("clicked", self._on_apply_zone, idx, cbtn)
            zrow.add_suffix(apply_z)
            zone_group.add(zrow)

        apply_all_row = Adw.ActionRow(title="Aplicar todas as 5 zonas de uma vez")
        apply_all_btn = Gtk.Button(label="Aplicar 5 zonas")
        apply_all_btn.add_css_class("suggested-action")
        apply_all_btn.set_valign(Gtk.Align.CENTER)
        apply_all_btn.connect("clicked", self._on_apply_all_zones)
        apply_all_row.add_suffix(apply_all_btn)
        zone_group.add(apply_all_row)

        self.add(zone_group)

    def _rgb_of(self, btn: Gtk.ColorDialogButton):
        rgba = btn.get_rgba()
        return int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255)

    def _on_apply_fixed(self, _btn) -> None:
        try:
            r, g, b = self._rgb_of(self._main_color_btn)
            set_fixed_color(self.kb, r, g, b, zone=0)
            self.on_notify("Cor fixa aplicada no G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_breathing(self, _btn) -> None:
        try:
            r, g, b = self._rgb_of(self._main_color_btn)
            set_breathing(
                self.kb,
                r,
                g,
                b,
                speed_ms=int(self._speed_scale.get_value()),
                brightness=int(self._bright_scale.get_value()),
            )
            self.on_notify("Efeito Respiração ativado no G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_cycle(self, _btn) -> None:
        try:
            set_color_cycle(
                self.kb,
                speed_ms=int(self._speed_scale.get_value()),
                brightness=int(self._bright_scale.get_value()),
            )
            self.on_notify("Ciclo RGB ativado no G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_turn_off(self, _btn) -> None:
        try:
            turn_off(self.kb)
            self.on_notify("LEDs do G213 desligados.")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_preset_clicked(self, _btn, rgb, label: str) -> None:
        self._main_color_btn.set_rgba(_make_rgba(*rgb))
        try:
            set_fixed_color(self.kb, *rgb, zone=0)
            self.on_notify(f"Preset '{label}' aplicado no G213!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_zone(self, _btn, zone: int, cbtn: Gtk.ColorDialogButton) -> None:
        try:
            set_fixed_color(self.kb, *self._rgb_of(cbtn), zone=zone)
            self.on_notify(f"Zona {zone} atualizada!")
        except Exception as exc:
            self.on_notify(str(exc))

    def _on_apply_all_zones(self, _btn) -> None:
        try:
            for idx, cbtn in enumerate(self._zone_buttons, start=1):
                set_fixed_color(self.kb, *self._rgb_of(cbtn), zone=idx)
            self.on_notify("Todas as 5 zonas do G213 foram atualizadas!")
        except Exception as exc:
            self.on_notify(str(exc))
