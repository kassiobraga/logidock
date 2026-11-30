"""Página do Mouse Logitech G102/G203 — silhueta 2D, DPI digitável e RGB animado ao vivo."""
from __future__ import annotations

import colorsys
import math
import time
from typing import Callable, List
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gdk, GLib, Gtk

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

QUICK_COLORS = [
    ("Azul G", (34, 184, 255)),
    ("Menta", (45, 212, 167)),
    ("Vermelho", (239, 68, 68)),
    ("Branco", (245, 245, 247)),
    ("Roxo", (168, 85, 247)),
    ("Laranja", (249, 115, 22)),
]

MODE_ORDER = [1, 2, 3, 0]  # Cor fixa, Ciclo de cores, Respiração, Desligado


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _make_rgba(r: int, g: int, b: int) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.red = r / 255.0
    rgba.green = g / 255.0
    rgba.blue = b / 255.0
    rgba.alpha = 1.0
    return rgba


def _nearest_dpi(target: int, allowed: List[int]) -> int:
    if not allowed:
        return max(50, min(8000, int(round(target / 50.0) * 50)))
    return min(allowed, key=lambda v: abs(v - target))


class MousePage(Gtk.Box):
    def __init__(self, mouse: MouseDevice, dark: bool, on_notify: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.set_vexpand(True)
        self.mouse = mouse
        self._dark = dark
        self.on_notify = on_notify

        self._valid_res: List[ResolutionInfo] = [r for r in mouse.resolutions if r.dpi > 0]
        self._selected_res: ResolutionInfo | None = next(
            (r for r in self._valid_res if r.is_active),
            self._valid_res[0] if self._valid_res else None,
        )
        self._allowed_dpis: List[int] = sorted(
            set(self._selected_res.available_dpis)
        ) if (self._selected_res and self._selected_res.available_dpis) else list(range(200, 8050, 50))
        self._syncing_dpi = False

        self._led = mouse.leds[0] if mouse.leds else None
        self._led_mode = self._led.mode if self._led else 1
        self._led_rgb = self._led.color if self._led else (34, 184, 255)
        if self._led_rgb == (0, 0, 0):
            self._led_rgb = (34, 184, 255)
        self._led_brightness = self._led.brightness if self._led else 200
        if self._led_brightness <= 0 and self._led_mode != 0:
            self._led_brightness = 200
        self._led_duration = self._led.duration if self._led else 3500
        if self._led_duration < 500:
            self._led_duration = 3500

        self._anim_source_id: int = 0
        self._anim_t0: float = time.monotonic()

        self._build_hero()
        self._build_dpi_card()
        self._build_perf_and_rgb_cards()

        self.connect("map", self._on_map)
        self.connect("unmap", self._on_unmap)
        self.connect("destroy", self._on_unmap)

    def _build_hero(self) -> None:
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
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
        header.append(info)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        chips.set_valign(Gtk.Align.CENTER)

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

        header.append(chips)
        self.append(header)

        split = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        split.set_hexpand(True)
        split.set_vexpand(True)

        sil_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sil_card.add_css_class("cartao-hero")
        sil_card.set_size_request(256, -1)
        sil_card.set_vexpand(True)

        stage = Gtk.Box()
        stage.add_css_class("stage-box")
        stage.set_vexpand(True)
        stage.set_hexpand(True)
        stage.set_halign(Gtk.Align.FILL)
        stage.set_valign(Gtk.Align.FILL)

        self._preview = SvgPreview(
            svg_g102(
                led_hex=_rgb_to_hex(self._led_rgb),
                led_on=(self._led_mode != 0),
                dark=self._dark,
                brightness=self._led_brightness / 255.0,
            ),
            content_width=196,
            content_height=242,
        )
        self._preview.set_halign(Gtk.Align.CENTER)
        self._preview.set_valign(Gtk.Align.CENTER)
        self._preview.set_vexpand(True)
        self._preview.set_hexpand(True)
        stage.append(self._preview)
        sil_card.append(stage)

        caption = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        cap_left = Gtk.Label(label="G102 · LIGHTSYNC", xalign=0)
        cap_left.add_css_class("subtitulo-discreto")
        cap_left.set_hexpand(True)
        caption.append(cap_left)

        init_hex = _rgb_to_hex(self._led_rgb).upper() if self._led_mode != 0 else "Desligado"
        self._sil_color_lbl = Gtk.Label(label=init_hex, xalign=1)
        self._sil_color_lbl.add_css_class("subtitulo-discreto")
        caption.append(self._sil_color_lbl)
        sil_card.append(caption)

        split.append(sil_card)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)

        self._controls_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self._controls_box.set_margin_end(4)
        scroll.set_child(self._controls_box)

        split.append(scroll)
        self.append(split)

    def _build_dpi_card(self) -> None:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("cartao")

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(label="Sensibilidade (DPI)", xalign=0)
        lbl.add_css_class("titulo-secao")
        lbl.set_hexpand(True)
        head.append(lbl)

        hint = Gtk.Label(label="Clique no estágio ou digite o valor exato")
        hint.add_css_class("subtitulo-discreto")
        head.append(hint)
        card.append(head)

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

        if self._selected_res:
            min_dpi = self._allowed_dpis[0]
            max_dpi = self._allowed_dpis[-1]

            edit_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            edit_row.set_margin_top(4)

            self._edit_label = Gtk.Label(label=f"Estágio {self._selected_res.index + 1}", xalign=0)
            self._edit_label.add_css_class("subtitulo-discreto")
            edit_row.append(self._edit_label)

            # Slider discreto sobre os passos exatos de hardware do G102
            self._dpi_scale = Gtk.Scale.new_with_range(
                Gtk.Orientation.HORIZONTAL,
                0,
                max(1, len(self._allowed_dpis) - 1),
                1,
            )
            self._dpi_scale.set_round_digits(0)
            self._dpi_scale.set_hexpand(True)
            self._dpi_scale.set_valign(Gtk.Align.CENTER)
            self._dpi_scale.connect("value-changed", self._on_dpi_scale_changed)
            edit_row.append(self._dpi_scale)

            # Campo editavel (digite ex: 2300 + Enter)
            adj = Gtk.Adjustment(
                value=self._selected_res.dpi,
                lower=min_dpi,
                upper=max_dpi,
                step_increment=50,
                page_increment=200,
            )
            self._dpi_spin = Gtk.SpinButton(adjustment=adj, climb_rate=50, digits=0)
            self._dpi_spin.set_numeric(True)
            self._dpi_spin.set_width_chars(5)
            self._dpi_spin.set_valign(Gtk.Align.CENTER)
            self._dpi_spin.set_tooltip_text("Digite o DPI desejado (ex: 2300) e pressione Enter")
            self._dpi_spin.connect("value-changed", self._on_dpi_spin_changed)
            self._dpi_spin.connect("activate", lambda _w: self._on_dpi_save(None))
            edit_row.append(self._dpi_spin)

            save_btn = Gtk.Button(label="Salvar DPI")
            save_btn.add_css_class("acao-primaria")
            save_btn.connect("clicked", self._on_dpi_save)
            edit_row.append(save_btn)

            self._set_dpi_controls(self._selected_res.dpi)
            card.append(edit_row)

        self._controls_box.append(card)

    def _set_dpi_controls(self, dpi: int) -> None:
        self._syncing_dpi = True
        try:
            nearest = _nearest_dpi(dpi, self._allowed_dpis)
            idx = self._allowed_dpis.index(nearest)
            self._dpi_scale.set_value(idx)
            self._dpi_spin.set_value(dpi)
        finally:
            self._syncing_dpi = False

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
        self._controls_box.append(perf_card)

        if not self._led:
            return

        # RGB Card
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

        # Mode pills in intuitive order
        avail_modes = set(self._led.available_modes or MODE_ORDER)
        ordered_modes = [m for m in MODE_ORDER if m in avail_modes]
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        mode_box.set_homogeneous(True)
        self._mode_buttons: List[tuple[int, Gtk.Button]] = []
        for mode in ordered_modes:
            btn = Gtk.Button(label=LED_MODE_NAMES.get(mode, f"Modo {mode}"))
            btn.add_css_class("pill-btn")
            if mode == self._led_mode:
                btn.add_css_class("ativo")
            btn.connect("clicked", self._on_mode_clicked, mode)
            mode_box.append(btn)
            self._mode_buttons.append((mode, btn))
        rgb_card.append(mode_box)

        # Contextual Color Row (shown only in Cor fixa & Respiração)
        self._color_section = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._color_section.set_margin_top(2)

        color_lbl = Gtk.Label(label="Cor")
        color_lbl.add_css_class("subtitulo-discreto")
        color_lbl.set_size_request(68, -1)
        color_lbl.set_xalign(0)
        self._color_section.append(color_lbl)

        self._color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
        self._color_btn.set_rgba(_make_rgba(*self._led_rgb))
        self._color_btn.set_valign(Gtk.Align.CENTER)
        self._color_btn.connect("notify::rgba", self._on_color_changed)
        self._color_section.append(self._color_btn)

        swatches = Gtk.FlowBox()
        swatches.set_selection_mode(Gtk.SelectionMode.NONE)
        swatches.set_homogeneous(True)
        swatches.set_min_children_per_line(2)
        swatches.set_max_children_per_line(6)
        swatches.set_column_spacing(6)
        swatches.set_row_spacing(6)
        swatches.set_hexpand(True)
        swatches.set_valign(Gtk.Align.CENTER)
        for label, rgb in QUICK_COLORS:
            b = Gtk.Button(label=label)
            b.add_css_class("pill-btn")
            b.connect("clicked", self._on_quick_color_clicked, rgb, label)
            swatches.append(b)
            child = b.get_parent()
            if child is not None:
                child.set_focusable(False)
        self._color_section.append(swatches)
        rgb_card.append(self._color_section)

        # Brightness Row (shown in Cor fixa, Ciclo de cores & Respiração)
        self._bright_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        blbl = Gtk.Label(label="Brilho")
        blbl.add_css_class("subtitulo-discreto")
        blbl.set_size_request(68, -1)
        blbl.set_xalign(0)
        self._bright_row.append(blbl)

        self._bright_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 255, 5)
        self._bright_scale.set_value(self._led_brightness)
        self._bright_scale.set_hexpand(True)
        self._bright_scale.set_valign(Gtk.Align.CENTER)
        self._bright_scale.connect("value-changed", self._on_bright_changed)
        self._bright_row.append(self._bright_scale)

        pct = int(round((self._led_brightness / 255.0) * 100))
        self._bright_val = Gtk.Label(label=f"{pct}%", xalign=1)
        self._bright_val.add_css_class("valor-num")
        self._bright_row.append(self._bright_val)
        rgb_card.append(self._bright_row)

        # Speed Row (shown only in Ciclo de cores & Respiração)
        self._speed_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        slbl = Gtk.Label(label="Velocidade")
        slbl.add_css_class("subtitulo-discreto")
        slbl.set_size_request(68, -1)
        slbl.set_xalign(0)
        self._speed_row.append(slbl)

        self._speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1000, 10000, 250)
        self._speed_scale.set_value(max(1000, min(10000, self._led_duration)))
        self._speed_scale.set_hexpand(True)
        self._speed_scale.set_valign(Gtk.Align.CENTER)
        self._speed_scale.connect("value-changed", self._on_speed_changed)
        self._speed_row.append(self._speed_scale)

        self._speed_val = Gtk.Label(label=f"{self._led_duration / 1000.0:.1f}s", xalign=1)
        self._speed_val.add_css_class("valor-num")
        self._speed_row.append(self._speed_val)
        rgb_card.append(self._speed_row)

        self._controls_box.append(rgb_card)
        self._sync_rgb_visibility()

    def _sync_rgb_visibility(self) -> None:
        if not self._led:
            return
        self._color_section.set_visible(self._led_mode in (1, 3))
        self._bright_row.set_visible(self._led_mode in (1, 2, 3))
        self._speed_row.set_visible(self._led_mode in (2, 3))

    def _start_or_stop_animation(self) -> None:
        if self._anim_source_id:
            GLib.source_remove(self._anim_source_id)
            self._anim_source_id = 0

        if self.get_mapped() and self._led_mode in (2, 3):
            self._anim_t0 = time.monotonic()
            self._anim_source_id = GLib.timeout_add(65, self._on_anim_tick)
        else:
            self._render_static_preview()

    def _render_preview(self, rgb: tuple[int, int, int], led_on: bool, brightness: float) -> None:
        hex_str = _rgb_to_hex(rgb).upper()
        self._preview.set_svg(
            svg_g102(
                led_hex=hex_str,
                led_on=led_on,
                dark=self._dark,
                brightness=brightness,
            )
        )
        self._sil_color_lbl.set_label(hex_str if led_on else "Desligado")

    def _render_static_preview(self) -> None:
        bright_norm = max(0.0, min(1.0, self._led_brightness / 255.0))
        self._render_preview(
            self._led_rgb,
            led_on=(self._led_mode != 0),
            brightness=bright_norm,
        )

    def _on_anim_tick(self) -> bool:
        if not self.get_mapped() or self._led_mode not in (2, 3):
            self._anim_source_id = 0
            return False

        elapsed_ms = (time.monotonic() - self._anim_t0) * 1000.0
        period = max(800.0, float(self._led_duration))
        phase = (elapsed_ms % period) / period
        max_bright = max(0.05, min(1.0, self._led_brightness / 255.0))

        if self._led_mode == 2:
            # Ciclo de cores: rotaciona matiz HSV suavemente
            r_f, g_f, b_f = colorsys.hsv_to_rgb(phase, 0.92, 1.0)
            rgb = (int(r_f * 255), int(g_f * 255), int(b_f * 255))
            self._render_preview(rgb, led_on=True, brightness=max_bright)
        elif self._led_mode == 3:
            # Respiração: pulso senoidal suave entre 12% e o brilho escolhido
            wave = 0.5 - 0.5 * math.cos(phase * 2.0 * math.pi)
            cur_bright = max_bright * (0.12 + 0.88 * wave)
            self._render_preview(self._led_rgb, led_on=True, brightness=cur_bright)
        return True

    def _on_map(self, _w) -> None:
        self._start_or_stop_animation()

    def _on_unmap(self, _w) -> None:
        if self._anim_source_id:
            GLib.source_remove(self._anim_source_id)
            self._anim_source_id = 0

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        if self._led_mode not in (2, 3):
            self._render_static_preview()

    # --- DPI callbacks ---

    def _on_stage_clicked(self, _btn: Gtk.Button, res: ResolutionInfo) -> None:
        self._selected_res = res
        for r, b in self._dpi_buttons:
            if r.path == res.path:
                b.add_css_class("ativo")
            else:
                b.remove_css_class("ativo")
        self._edit_label.set_label(f"Estágio {res.index + 1}")
        self._set_dpi_controls(res.dpi)
        try:
            set_active_resolution(self.mouse.path, res.path)
            self._dpi_badge.set_label(f"{res.dpi} DPI")
            self.on_notify(f"DPI ativo alterado para {res.dpi} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao trocar DPI: {exc}")

    def _on_dpi_scale_changed(self, scale: Gtk.Scale) -> None:
        if self._syncing_dpi:
            return
        idx = int(round(scale.get_value()))
        idx = max(0, min(len(self._allowed_dpis) - 1, idx))
        dpi = self._allowed_dpis[idx]
        self._syncing_dpi = True
        try:
            self._dpi_spin.set_value(dpi)
        finally:
            self._syncing_dpi = False

    def _on_dpi_spin_changed(self, spin: Gtk.SpinButton) -> None:
        if self._syncing_dpi:
            return
        raw = int(round(spin.get_value()))
        nearest = _nearest_dpi(raw, self._allowed_dpis)
        idx = self._allowed_dpis.index(nearest)
        self._syncing_dpi = True
        try:
            self._dpi_scale.set_value(idx)
        finally:
            self._syncing_dpi = False

    def _on_dpi_save(self, _btn) -> None:
        if not self._selected_res:
            return
        self._dpi_spin.update()
        typed = int(round(self._dpi_spin.get_value()))
        dpi = _nearest_dpi(typed, self._allowed_dpis)
        self._set_dpi_controls(dpi)
        try:
            set_resolution_dpi(self.mouse.path, self._selected_res.path, dpi)
            self._selected_res.dpi = dpi
            for r, b in self._dpi_buttons:
                if r.path == self._selected_res.path:
                    b.set_label(f"{dpi} DPI")
            self._dpi_badge.set_label(f"{dpi} DPI")
            if dpi != typed:
                self.on_notify(f"Ajustado para {dpi} DPI (passo nativo mais próximo de {typed})")
            else:
                self.on_notify(f"Estágio {self._selected_res.index + 1} salvo em {dpi} DPI")
        except Exception as exc:
            self.on_notify(f"Erro ao salvar DPI: {exc}")

    # --- Polling Rate ---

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

    # --- RGB callbacks ---

    def _commit_led(self, toast_msg: str | None = None) -> None:
        if not self._led:
            return
        try:
            set_led(
                self.mouse.path,
                self._led.path,
                self._led_mode,
                self._led_rgb,
                self._led_brightness,
                self._led_duration,
            )
            if toast_msg:
                self.on_notify(toast_msg)
        except Exception as exc:
            self.on_notify(f"Erro ao aplicar RGB: {exc}")

    def _on_mode_clicked(self, _btn: Gtk.Button, mode: int) -> None:
        self._led_mode = mode
        for m, b in self._mode_buttons:
            if m == mode:
                b.add_css_class("ativo")
            else:
                b.remove_css_class("ativo")
        mode_name = LED_MODE_NAMES.get(mode, f"Modo {mode}")
        self._led_badge.set_label(mode_name)
        self._sync_rgb_visibility()
        self._start_or_stop_animation()
        self._commit_led(f"Modo '{mode_name}' aplicado no {self.mouse.name}!")

    def _on_color_changed(self, btn: Gtk.ColorDialogButton, _pspec) -> None:
        rgba = btn.get_rgba()
        self._led_rgb = (int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255))
        if self._led_mode in (0, 2):
            self._led_mode = 1
            for m, b in self._mode_buttons:
                if m == 1:
                    b.add_css_class("ativo")
                else:
                    b.remove_css_class("ativo")
            self._led_badge.set_label(LED_MODE_NAMES[1])
            self._sync_rgb_visibility()
            self._start_or_stop_animation()
        elif self._led_mode == 1:
            self._render_static_preview()
        self._commit_led(f"Cor {_rgb_to_hex(self._led_rgb).upper()} aplicada no {self.mouse.name}!")

    def _on_quick_color_clicked(self, _btn: Gtk.Button, rgb: tuple[int, int, int], label: str) -> None:
        self._led_rgb = rgb
        self._color_btn.set_rgba(_make_rgba(*rgb))
        if self._led_mode not in (1, 3):
            self._led_mode = 1
            for m, b in self._mode_buttons:
                if m == 1:
                    b.add_css_class("ativo")
                else:
                    b.remove_css_class("ativo")
            self._led_badge.set_label(LED_MODE_NAMES[1])
            self._sync_rgb_visibility()
            self._start_or_stop_animation()
        elif self._led_mode == 1:
            self._render_static_preview()
        self._commit_led(f"Cor '{label}' aplicada no {self.mouse.name}!")

    def _on_bright_changed(self, scale: Gtk.Scale) -> None:
        self._led_brightness = int(round(scale.get_value()))
        pct = int(round((self._led_brightness / 255.0) * 100))
        self._bright_val.set_label(f"{pct}%")
        if self._led_mode == 1:
            self._render_static_preview()

    def _on_speed_changed(self, scale: Gtk.Scale) -> None:
        self._led_duration = int(round(scale.get_value()))
        self._speed_val.set_label(f"{self._led_duration / 1000.0:.1f}s")

    def _on_apply_led(self, _btn: Gtk.Button) -> None:
        mode_name = LED_MODE_NAMES.get(self._led_mode, "RGB")
        pct = int(round((self._led_brightness / 255.0) * 100))
        if self._led_mode == 0:
            msg = f"LED do {self.mouse.name} desligado."
        elif self._led_mode == 1:
            msg = f"Cor fixa {_rgb_to_hex(self._led_rgb).upper()} ({pct}% brilho) aplicada!"
        elif self._led_mode == 2:
            msg = f"Ciclo de cores ({self._led_duration / 1000.0:.1f}s · {pct}% brilho) aplicado!"
        else:
            msg = f"Respiração {_rgb_to_hex(self._led_rgb).upper()} ({self._led_duration / 1000.0:.1f}s · {pct}%) aplicada!"
        self._commit_led(msg)
