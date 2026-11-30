"""Página de configuração do Mouse (via ratbagd / org.freedesktop.ratbag1)."""
from __future__ import annotations

from typing import Callable
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from ..backends.ratbag_mouse import (
    LED_MODE_NAMES,
    MouseDevice,
    set_active_resolution,
    set_led,
    set_report_rate,
    set_resolution_dpi,
)


class MousePage(Adw.PreferencesPage):
    def __init__(self, mouse: MouseDevice, on_notify: Callable[[str], None]):
        super().__init__()
        self.mouse = mouse
        self.on_notify = on_notify

        # Hero header
        hero_group = Adw.PreferencesGroup()
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hero.add_css_class("device-hero")

        icon = Gtk.Image.new_from_icon_name("input-mouse-symbolic")
        icon.set_pixel_size(44)
        hero.append(icon)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        text_box.set_hexpand(True)
        title = Gtk.Label(label=mouse.name, xalign=0)
        title.add_css_class("device-title")
        subtitle = Gtk.Label(
            label=f"Modelo: {mouse.model}  •  {mouse.button_count} botões  •  {mouse.report_rate} Hz",
            xalign=0,
        )
        subtitle.add_css_class("device-subtitle")
        text_box.append(title)
        text_box.append(subtitle)
        hero.append(text_box)

        badge = Gtk.Label(label="ratbagd ativo")
        badge.add_css_class("pill-badge")
        badge.set_valign(Gtk.Align.CENTER)
        hero.append(badge)

        hero_group.add(hero)
        self.add(hero_group)

        # DPI Group
        dpi_group = Adw.PreferencesGroup(
            title="Sensibilidade (DPI)",
            description="Escolha o estágio ativo ou ajuste o valor de DPI de cada nível.",
        )

        active_group_btn: Gtk.CheckButton | None = None
        for res in mouse.resolutions:
            if res.dpi <= 0:
                continue
            min_dpi = min(res.available_dpis) if res.available_dpis else 200
            max_dpi = max(res.available_dpis) if res.available_dpis else 8000
            step = 50
            if len(res.available_dpis) >= 2:
                diffs = [
                    res.available_dpis[i + 1] - res.available_dpis[i]
                    for i in range(len(res.available_dpis) - 1)
                    if res.available_dpis[i + 1] > res.available_dpis[i]
                ]
                if diffs:
                    step = min(diffs)

            row = Adw.SpinRow.new_with_range(min_dpi, max_dpi, step)
            row.set_title(f"Estágio {res.index + 1}")
            row.set_subtitle("Ativo" if res.is_active else "Disponível")
            row.set_value(res.dpi if res.dpi > 0 else min_dpi)

            radio = Gtk.CheckButton()
            if active_group_btn is None:
                active_group_btn = radio
            else:
                radio.set_group(active_group_btn)
            radio.set_active(res.is_active)
            radio.set_valign(Gtk.Align.CENTER)
            radio.set_tooltip_text("Definir este estágio como ativo")
            radio.connect("toggled", self._on_stage_toggled, res.path, row)
            row.add_prefix(radio)

            apply_btn = Gtk.Button(label="Aplicar")
            apply_btn.set_valign(Gtk.Align.CENTER)
            apply_btn.connect("clicked", self._on_dpi_apply, res.path, row)
            row.add_suffix(apply_btn)

            dpi_group.add(row)

        self.add(dpi_group)

        # Polling Rate Group
        perf_group = Adw.PreferencesGroup(title="Desempenho")
        rates = mouse.available_report_rates or [125, 250, 500, 1000]
        rate_model = Gtk.StringList.new([f"{r} Hz" for r in rates])
        self._rates = rates
        rate_row = Adw.ComboRow(title="Taxa de Polling (Report Rate)", subtitle="Frequência de comunicação USB")
        rate_row.set_model(rate_model)
        if mouse.report_rate in rates:
            rate_row.set_selected(rates.index(mouse.report_rate))
        rate_row.connect("notify::selected", self._on_rate_changed)
        perf_group.add(rate_row)
        self.add(perf_group)

        # LED RGB Group
        if mouse.leds:
            led = mouse.leds[0]
            self._led = led
            led_group = Adw.PreferencesGroup(title="Iluminação RGB (LIGHTSYNC)")

            modes = led.available_modes or [0, 1, 2, 3]
            self._led_modes = modes
            mode_labels = [LED_MODE_NAMES.get(m, f"Modo {m}") for m in modes]
            self._mode_row = Adw.ComboRow(title="Efeito de iluminação")
            self._mode_row.set_model(Gtk.StringList.new(mode_labels))
            if led.mode in modes:
                self._mode_row.set_selected(modes.index(led.mode))
            led_group.add(self._mode_row)

            color_row = Adw.ActionRow(title="Cor do LED", subtitle="Usada nos modos Cor fixa e Respiração")
            rgba = Gdk.RGBA()
            rgba.red = led.color[0] / 255.0
            rgba.green = led.color[1] / 255.0
            rgba.blue = led.color[2] / 255.0
            rgba.alpha = 1.0
            self._color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
            self._color_btn.set_rgba(rgba)
            self._color_btn.set_valign(Gtk.Align.CENTER)
            color_row.add_suffix(self._color_btn)
            led_group.add(color_row)

            bright_row = Adw.ActionRow(title="Brilho")
            self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 255, 5)
            self._bright_scale.set_value(led.brightness)
            self._bright_scale.set_size_request(180, -1)
            self._bright_scale.set_valign(Gtk.Align.CENTER)
            bright_row.add_suffix(self._bright_scale)
            led_group.add(bright_row)

            apply_led_row = Adw.ActionRow(title="Salvar no mouse", subtitle="Grava a configuração RGB na memória")
            btn = Gtk.Button(label="Aplicar RGB")
            btn.add_css_class("suggested-action")
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect("clicked", self._on_apply_led)
            apply_led_row.add_suffix(btn)
            led_group.add(apply_led_row)

            self.add(led_group)

    def _on_stage_toggled(self, radio: Gtk.CheckButton, res_path: str, row: Adw.SpinRow) -> None:
        if not radio.get_active():
            return
        try:
            set_active_resolution(self.mouse.path, res_path)
            self.on_notify(f"DPI ativo alterado para {int(row.get_value())} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao trocar DPI: {exc}")

    def _on_dpi_apply(self, _btn: Gtk.Button, res_path: str, row: Adw.SpinRow) -> None:
        dpi = int(row.get_value())
        try:
            set_resolution_dpi(self.mouse.path, res_path, dpi)
            self.on_notify(f"Estágio atualizado para {dpi} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao gravar DPI: {exc}")

    def _on_rate_changed(self, row: Adw.ComboRow, _pspec) -> None:
        idx = row.get_selected()
        if idx < 0 or idx >= len(self._rates):
            return
        rate = self._rates[idx]
        try:
            set_report_rate(self.mouse.path, self.mouse.profile_path, rate)
            self.on_notify(f"Taxa de polling definida para {rate} Hz")
        except Exception as exc:
            self.on_notify(f"Erro ao alterar polling rate: {exc}")

    def _on_apply_led(self, _btn: Gtk.Button) -> None:
        idx = self._mode_row.get_selected()
        mode = self._led_modes[idx] if 0 <= idx < len(self._led_modes) else 1
        rgba = self._color_btn.get_rgba()
        color = (int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255))
        brightness = int(self._bright_scale.get_value())
        try:
            set_led(self.mouse.path, self._led.path, mode, color, brightness, self._led.duration)
            self.on_notify("Iluminação RGB do mouse aplicada!")
        except Exception as exc:
            self.on_notify(f"Erro ao aplicar LED: {exc}")
