"""Página do Mouse Logitech G102/G203 (identidade visual família Capture)."""
from __future__ import annotations

from typing import Callable, List
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gdk, Gtk

from ..backends.ratbag_mouse import (
    LED_MODE_NAMES,
    MouseDevice,
    ResolutionInfo,
    set_active_resolution,
    set_led,
    set_report_rate,
    set_resolution_dpi,
)
from .silhouettes import SvgPreview, svg_g102


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _make_rgba(r: int, g: int, b: int) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red = r / 255.0
    rgba.green = g / 255.0
    rgba.blue = b / 255.0
    rgba.alpha = 1.0
    return rgba


class MousePage(Gtk.Box):
    def __init__(self, mouse: MouseDevice, dark: bool, on_notify: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.mouse = mouse
        self._dark = dark
        self.on_notify = on_notify

        self._valid_res: List[ResolutionInfo] = [r for r in mouse.resolutions if r.dpi > 0]
        self._selected_res: ResolutionInfo | None = next(
            (r for r in self._valid_res if r.is_active),
            self._valid_res[0] if self._valid_res else None,
        )
        self._led = mouse.leds[0] if mouse.leds else None
        self._led_mode = self._led.mode if self._led else 1
        self._led_rgb = self._led.color if self._led else (45, 212, 167)
        if self._led_rgb == (0, 0, 0) and self._led_mode != 0:
            self._led_rgb = (45, 212, 167)

        self._build_hero()
        self._build_dpi_card()
        self._build_perf_and_rgb_cards()

    def _build_hero(self) -> None:
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)
        hero.add_css_class("cartao-hero")

        stage = Gtk.Box()
        stage.add_css_class("stage-box")
        stage.set_valign(Gtk.Align.CENTER)
        self._preview = SvgPreview(
            svg_g102(led_hex=_rgb_to_hex(self._led_rgb), led_on=(self._led_mode != 0), dark=self._dark),
            content_width=136,
            content_height=162,
        )
        stage.append(self._preview)
        hero.append(stage)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        info.set_valign(Gtk.Align.CENTER)
        info.set_hexpand(True)

        title = Gtk.Label(label=self.mouse.name, xalign=0)
        title.add_css_class("titulo-dispositivo")
        info.append(title)

        sub_parts = [f"{self.mouse.button_count} botões"]
        if self.mouse.model:
            sub_parts.append(self.mouse.model)
        subtitle = Gtk.Label(label=" · ".join(sub_parts), xalign=0)
        subtitle.add_css_class("subtitulo-discreto")
        info.append(subtitle)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        chips.set_margin_top(6)

        active_dpi = self._selected_res.dpi if self._selected_res else 1600
        self._dpi_badge = Gtk.Label(label=f"{active_dpi} DPI")
        self._dpi_badge.add_css_class("pill-accent")
        chips.append(self._dpi_badge)

        self._rate_badge = Gtk.Label(label=f"{self.mouse.report_rate} Hz")
        self._rate_badge.add_css_class("pill-chip")
        chips.append(self._rate_badge)

        self._led_badge = Gtk.Label(label=LED_MODE_NAMES.get(self._led_mode, "RGB"))
        self._led_badge.add_css_class("pill-chip")
        chips.append(self._led_badge)

        info.append(chips)
        hero.append(info)
        self.append(hero)

    def _build_dpi_card(self) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("cartao")

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(label="Sensibilidade (DPI)", xalign=0)
        lbl.add_css_class("titulo-secao")
        lbl.set_hexpand(True)
        head.append(lbl)

        hint = Gtk.Label(label="Clique no estágio para ativar")
        hint.add_css_class("subtitulo-discreto")
        head.append(hint)
        card.append(head)

        # Stage selector pills
        pills_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        pills_box.set_homogeneous(True)
        self._dpi_buttons: List[tuple[ResolutionInfo, Gtk.Button]] = []

        for res in self._valid_res:
            btn = Gtk.Button(label=f"{res.dpi} DPI")
            btn.add_css_class("pill-btn")
            if self._selected_res and res.path == self._selected_res.path:
                btn.add_css_class("ativo")
            btn.connect("clicked", self._on_stage_clicked, res)
            pills_box.append(btn)
            self._dpi_buttons.append((res, btn))
        card.append(pills_box)

        # Fine adjustment row for selected stage
        if self._selected_res:
            avail = self._selected_res.available_dpis
            min_dpi = min(avail) if avail else 200
            max_dpi = max(avail) if avail else 8000
            step = 50
            if len(avail) >= 2:
                diffs = [avail[i + 1] - avail[i] for i in range(len(avail) - 1) if avail[i + 1] > avail[i]]
                if diffs:
                    step = min(diffs)

            edit_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            edit_row.set_margin_top(4)

            self._edit_label = Gtk.Label(label=f"Ajustar estágio {self._selected_res.index + 1}", xalign=0)
            self._edit_label.add_css_class("subtitulo-discreto")
            edit_row.append(self._edit_label)

            self._dpi_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, min_dpi, max_dpi, step)
            self._dpi_scale.set_value(self._selected_res.dpi)
            self._dpi_scale.set_hexpand(True)
            self._dpi_scale.set_valign(Gtk.Align.CENTER)
            self._dpi_scale.connect("value-changed", self._on_dpi_scale_changed)
            edit_row.append(self._dpi_scale)

            self._dpi_val_lbl = Gtk.Label(label=f"{self._selected_res.dpi}")
            self._dpi_val_lbl.add_css_class("valor-num")
            edit_row.append(self._dpi_val_lbl)

            save_btn = Gtk.Button(label="Salvar DPI")
            save_btn.add_css_class("acao-primaria")
            save_btn.connect("clicked", self._on_dpi_save)
            edit_row.append(save_btn)

            card.append(edit_row)

        self.append(card)

    def _build_perf_and_rgb_cards(self) -> None:
        # Polling Rate Card
        perf_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        perf_card.add_css_class("cartao")

        phead = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        plbl = Gtk.Label(label="Taxa de Polling", xalign=0)
        plbl.add_css_class("titulo-secao")
        plbl.set_hexpand(True)
        phead.append(plbl)

        psub = Gtk.Label(label="Frequência USB")
        psub.add_css_class("subtitulo-discreto")
        phead.append(psub)
        perf_card.append(phead)

        rates = self.mouse.available_report_rates or [125, 250, 500, 1000]
        rate_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        rate_box.set_homogeneous(True)
        self._rate_buttons: List[tuple[int, Gtk.Button]] = []
        for rate in rates:
            btn = Gtk.Button(label=f"{rate} Hz")
            btn.add_css_class("pill-btn")
            if rate == self.mouse.report_rate:
                btn.add_css_class("ativo")
            btn.connect("clicked", self._on_rate_clicked, rate)
            rate_box.append(btn)
            self._rate_buttons.append((rate, btn))
        perf_card.append(rate_box)
        self.append(perf_card)

        # RGB Card
        if not self._led:
            return

        rgb_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        rgb_card.add_css_class("cartao")

        rhead = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        rlbl = Gtk.Label(label="Iluminação RGB", xalign=0)
        rlbl.add_css_class("titulo-secao")
        rlbl.set_hexpand(True)
        rhead.append(rlbl)

        apply_btn = Gtk.Button(label="Aplicar RGB")
        apply_btn.add_css_class("acao-primaria")
        apply_btn.connect("clicked", self._on_apply_led)
        rhead.append(apply_btn)
        rgb_card.append(rhead)

        # Mode pills
        modes = self._led.available_modes or [1, 2, 3, 0]
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        mode_box.set_homogeneous(True)
        self._mode_buttons: List[tuple[int, Gtk.Button]] = []
        for mode in modes:
            btn = Gtk.Button(label=LED_MODE_NAMES.get(mode, f"Modo {mode}"))
            btn.add_css_class("pill-btn")
            if mode == self._led_mode:
                btn.add_css_class("ativo")
            btn.connect("clicked", self._on_mode_clicked, mode)
            mode_box.append(btn)
            self._mode_buttons.append((mode, btn))
        rgb_card.append(mode_box)

        # Color + Brightness row
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        controls.set_margin_top(2)

        color_lbl = Gtk.Label(label="Cor")
        color_lbl.add_css_class("subtitulo-discreto")
        controls.append(color_lbl)

        self._color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
        self._color_btn.set_rgba(_make_rgba(*self._led_rgb))
        self._color_btn.set_valign(Gtk.Align.CENTER)
        self._color_btn.connect("notify::rgba", self._on_color_changed)
        controls.append(self._color_btn)

        bright_lbl = Gtk.Label(label="Brilho")
        bright_lbl.add_css_class("subtitulo-discreto")
        bright_lbl.set_margin_start(8)
        controls.append(bright_lbl)

        self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 255, 5)
        self._bright_scale.set_value(self._led.brightness)
        self._bright_scale.set_hexpand(True)
        self._bright_scale.set_valign(Gtk.Align.CENTER)
        self._bright_scale.connect("value-changed", self._on_bright_changed)
        controls.append(self._bright_scale)

        pct = int(round((self._led.brightness / 255.0) * 100))
        self._bright_val = Gtk.Label(label=f"{pct}%")
        self._bright_val.add_css_class("valor-num")
        controls.append(self._bright_val)

        rgb_card.append(controls)
        self.append(rgb_card)

    def _refresh_preview(self) -> None:
        self._preview.set_svg(
            svg_g102(led_hex=_rgb_to_hex(self._led_rgb), led_on=(self._led_mode != 0), dark=self._dark)
        )

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        self._refresh_preview()

    def _on_stage_clicked(self, _btn: Gtk.Button, res: ResolutionInfo) -> None:
        self._selected_res = res
        for r, b in self._dpi_buttons:
            if r.path == res.path:
                b.add_css_class("ativo")
            else:
                b.remove_css_class("ativo")
        self._dpi_scale.set_value(res.dpi)
        self._dpi_val_lbl.set_label(str(res.dpi))
        self._edit_label.set_label(f"Ajustar estágio {res.index + 1}")
        try:
            set_active_resolution(self.mouse.path, res.path)
            self._dpi_badge.set_label(f"{res.dpi} DPI")
            self.on_notify(f"DPI ativo alterado para {res.dpi} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao trocar DPI: {exc}")

    def _on_dpi_scale_changed(self, scale: Gtk.Scale) -> None:
        self._dpi_val_lbl.set_label(str(int(round(scale.get_value()))))

    def _on_dpi_save(self, _btn: Gtk.Button) -> None:
        if not self._selected_res:
            return
        dpi = int(round(self._dpi_scale.get_value()))
        try:
            set_resolution_dpi(self.mouse.path, self._selected_res.path, dpi)
            self._selected_res.dpi = dpi
            for r, b in self._dpi_buttons:
                if r.path == self._selected_res.path:
                    b.set_label(f"{dpi} DPI")
            self._dpi_badge.set_label(f"{dpi} DPI")
            self.on_notify(f"Estágio {self._selected_res.index + 1} salvo em {dpi} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao salvar DPI: {exc}")

    def _on_rate_clicked(self, _btn: Gtk.Button, rate: int) -> None:
        try:
            set_report_rate(self.mouse.path, self.mouse.profile_path, rate)
            self.mouse.report_rate = rate
            for r, b in self._rate_buttons:
                if r == rate:
                    b.add_css_class("ativo")
                else:
                    b.remove_css_class("ativo")
            self._rate_badge.set_label(f"{rate} Hz")
            self.on_notify(f"Taxa de polling alterada para {rate} Hz")
        except Exception as exc:
            self.on_notify(f"Erro ao alterar polling rate: {exc}")

    def _on_mode_clicked(self, _btn: Gtk.Button, mode: int) -> None:
        self._led_mode = mode
        for m, b in self._mode_buttons:
            if m == mode:
                b.add_css_class("ativo")
            else:
                b.remove_css_class("ativo")
        self._led_badge.set_label(LED_MODE_NAMES.get(mode, f"Modo {mode}"))
        self._refresh_preview()

    def _on_color_changed(self, btn: Gtk.ColorDialogButton, _pspec) -> None:
        rgba = btn.get_rgba()
        self._led_rgb = (int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255))
        if self._led_mode == 0:
            self._on_mode_clicked(btn, 1)
        else:
            self._refresh_preview()

    def _on_bright_changed(self, scale: Gtk.Scale) -> None:
        pct = int(round((scale.get_value() / 255.0) * 100))
        self._bright_val.set_label(f"{pct}%")

    def _on_apply_led(self, _btn: Gtk.Button) -> None:
        if not self._led:
            return
        brightness = int(round(self._bright_scale.get_value()))
        try:
            set_led(
                self.mouse.path,
                self._led.path,
                self._led_mode,
                self._led_rgb,
                brightness,
                self._led.duration,
            )
            self.on_notify("Iluminação RGB aplicada no Logitech G102!")
        except Exception as exc:
            self.on_notify(f"Erro ao aplicar LED: {exc}")
