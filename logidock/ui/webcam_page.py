"""Página da Webcam C525 — silhueta SVG, grupos V4L2 e dependências Auto/Manual."""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk

from ..backends.v4l2_webcam import (
    V4L2_CTRL_TYPE_BOOLEAN,
    V4L2_CTRL_TYPE_INTEGER,
    V4L2_CTRL_TYPE_MENU,
    WebcamControl,
    WebcamDevice,
    reset_webcam_defaults,
    set_webcam_control,
)
from .silhouettes import SvgPreview, svg_c525

CTRL_LABELS_PT: Dict[str, str] = {
    "Brightness": "Brilho",
    "Contrast": "Contraste",
    "Saturation": "Saturação",
    "White Balance, Automatic": "Balanço de Branco Automático",
    "White Balance Temperature, Auto": "Balanço de Branco Automático",
    "White Balance Temperature": "Temperatura de Cor (K)",
    "Gain": "Ganho",
    "Power Line Frequency": "Frequência da Rede (50/60 Hz)",
    "Sharpness": "Nitidez",
    "Backlight Compensation": "Compensação de Luz de Fundo",
    "Auto Exposure": "Exposição Automática",
    "Exposure, Auto": "Exposição Automática",
    "Exposure Time, Absolute": "Tempo de Exposição",
    "Exposure (Absolute)": "Tempo de Exposição",
    "Exposure, Dynamic Framerate": "FPS Dinâmico na Exposição",
    "Focus, Automatic Continuous": "Foco Automático Contínuo",
    "Focus, Auto": "Foco Automático",
    "Focus, Absolute": "Foco Manual",
    "Zoom, Absolute": "Zoom",
    "Pan, Absolute": "Pan (Horizontal)",
    "Tilt, Absolute": "Tilt (Vertical)",
}

MENU_LABELS_PT: Dict[str, str] = {
    "Disabled": "Desligada",
    "50 Hz": "50 Hz",
    "60 Hz": "60 Hz",
    "Manual Mode": "Manual",
    "Aperture Priority Mode": "Automático (Prioridade de Abertura)",
    "Shutter Priority Mode": "Prioridade de Obturador",
    "Auto Mode": "Automático",
}

IMAGE_CTRL_ORDER: Tuple[str, ...] = (
    "Brightness",
    "Contrast",
    "Saturation",
    "Sharpness",
    "Gain",
    "Backlight Compensation",
    "Power Line Frequency",
)

OPTICS_CTRL_ORDER: Tuple[str, ...] = (
    "White Balance, Automatic",
    "White Balance Temperature, Auto",
    "White Balance Temperature",
    "Auto Exposure",
    "Exposure, Auto",
    "Exposure Time, Absolute",
    "Exposure (Absolute)",
    "Exposure, Dynamic Framerate",
    "Focus, Automatic Continuous",
    "Focus, Auto",
    "Focus, Absolute",
)

PTZ_CTRL_ORDER: Tuple[str, ...] = (
    "Zoom, Absolute",
    "Pan, Absolute",
    "Tilt, Absolute",
)


def _sort_by_order(ctrls: List[WebcamControl], order: Tuple[str, ...]) -> List[WebcamControl]:
    rank = {name: idx for idx, name in enumerate(order)}
    return sorted(ctrls, key=lambda c: rank.get(c.name, len(order)))


class WebcamPage(Gtk.Box):
    """Página de configuração V4L2 em tempo real para a Webcam Logitech C525."""

    def __init__(self, cam: WebcamDevice, dark: bool, on_notify: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.set_vexpand(True)
        self.cam = cam
        self._dark = dark
        self.on_notify = on_notify
        self._widgets: List[Tuple[WebcamControl, Gtk.Widget, Gtk.Label | None]] = []
        self._ctrl_by_name: Dict[str, WebcamControl] = {c.name: c for c in cam.controls}
        self._ctrl_rows: Dict[str, Gtk.Box] = {}
        self._suppress = False

        self._build_hero()
        self._build_control_cards()
        self._sync_control_sensitivity()

    def _build_hero(self) -> None:
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        info.set_hexpand(True)

        title = Gtk.Label(label=self.cam.name, xalign=0)
        title.add_css_class("titulo-dispositivo")
        info.append(title)

        sub = Gtk.Label(label=f"{self.cam.path} · driver {self.cam.driver}", xalign=0)
        sub.add_css_class("subtitulo-discreto")
        info.append(sub)
        header.append(info)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        chips.set_valign(Gtk.Align.CENTER)

        c1 = Gtk.Label(label=f"{len(self.cam.controls)} controles V4L2")
        c1.add_css_class("pill-accent")
        chips.append(c1)

        c2 = Gtk.Label(label="Tempo real")
        c2.add_css_class("pill-chip")
        chips.append(c2)

        reset_btn = Gtk.Button(label="Restaurar padrões")
        reset_btn.add_css_class("pill-btn")
        reset_btn.set_valign(Gtk.Align.CENTER)
        reset_btn.connect("clicked", self._on_reset)
        chips.append(reset_btn)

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
            svg_c525(active=True, dark=self._dark),
            content_width=206,
            content_height=146,
        )
        self._preview.set_halign(Gtk.Align.CENTER)
        self._preview.set_valign(Gtk.Align.CENTER)
        self._preview.set_vexpand(True)
        self._preview.set_hexpand(True)
        stage.append(self._preview)
        sil_card.append(stage)

        caption = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        cap_left = Gtk.Label(label=f"C525 · {self.cam.path}", xalign=0)
        cap_left.add_css_class("subtitulo-discreto")
        cap_left.set_hexpand(True)
        caption.append(cap_left)

        cap_right = Gtk.Label(label="LED Âmbar", xalign=1)
        cap_right.add_css_class("subtitulo-discreto")
        caption.append(cap_right)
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

    def _build_control_cards(self) -> None:
        image_set = set(IMAGE_CTRL_ORDER)
        optics_set = set(OPTICS_CTRL_ORDER)
        ptz_set = set(PTZ_CTRL_ORDER)

        image_ctrls = _sort_by_order(
            [c for c in self.cam.controls if c.name in image_set],
            IMAGE_CTRL_ORDER,
        )
        optics_ctrls = _sort_by_order(
            [c for c in self.cam.controls if c.name in optics_set],
            OPTICS_CTRL_ORDER,
        )
        ptz_ctrls = _sort_by_order(
            [c for c in self.cam.controls if c.name in ptz_set],
            PTZ_CTRL_ORDER,
        )
        known_set = image_set | optics_set | ptz_set
        extra_ctrls = [c for c in self.cam.controls if c.name not in known_set]

        if image_ctrls:
            self._controls_box.append(self._make_group_card("Imagem e Iluminação", image_ctrls))
        if optics_ctrls:
            self._controls_box.append(self._make_group_card("Cor, Exposição e Foco", optics_ctrls))
        if ptz_ctrls:
            self._controls_box.append(self._make_group_card("Enquadramento (Pan / Tilt / Zoom)", ptz_ctrls))
        if extra_ctrls:
            self._controls_box.append(self._make_group_card("Outros Controles", extra_ctrls))

    def _make_group_card(self, heading: str, ctrls: List[WebcamControl]) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        card.add_css_class("cartao")

        title = Gtk.Label(label=heading, xalign=0)
        title.add_css_class("titulo-secao")
        card.append(title)

        for idx, ctrl in enumerate(ctrls):
            if idx > 0:
                sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
                sep.set_opacity(0.35)
                card.append(sep)
            card.append(self._make_ctrl_row(ctrl))

        return card

    def _make_ctrl_row(self, ctrl: WebcamControl) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.set_margin_top(2)
        row.set_margin_bottom(2)
        self._ctrl_rows[ctrl.name] = row

        label_pt = CTRL_LABELS_PT.get(ctrl.name, ctrl.name)
        lbl = Gtk.Label(label=label_pt, xalign=0)
        lbl.set_hexpand(True)
        row.append(lbl)

        is_binary_toggle = ctrl.ctrl_type == V4L2_CTRL_TYPE_BOOLEAN or (
            ctrl.ctrl_type == V4L2_CTRL_TYPE_INTEGER
            and ctrl.minimum == 0
            and ctrl.maximum == 1
            and max(1, ctrl.step) == 1
        )
        if is_binary_toggle:
            sw = Gtk.Switch()
            sw.set_active(bool(ctrl.value))
            sw.set_valign(Gtk.Align.CENTER)
            sw.connect("notify::active", self._on_bool_changed, ctrl)
            self._widgets.append((ctrl, sw, None))
            row.append(sw)

        elif ctrl.ctrl_type == V4L2_CTRL_TYPE_MENU and ctrl.menu_items:
            keys = sorted(ctrl.menu_items.keys())
            labels = [MENU_LABELS_PT.get(ctrl.menu_items[k], ctrl.menu_items[k]) for k in keys]
            dd = Gtk.DropDown.new_from_strings(labels)
            if ctrl.value in keys:
                dd.set_selected(keys.index(ctrl.value))
            dd.set_valign(Gtk.Align.CENTER)
            dd.connect("notify::selected", self._on_menu_changed, ctrl, keys)
            self._widgets.append((ctrl, dd, None))
            row.append(dd)

        elif ctrl.ctrl_type == V4L2_CTRL_TYPE_INTEGER:
            upper = ctrl.maximum if ctrl.maximum > ctrl.minimum else ctrl.minimum + 1
            step = max(1, ctrl.step)
            scale = Gtk.Scale.new_with_range(
                Gtk.Orientation.HORIZONTAL, ctrl.minimum, upper, step
            )
            scale.set_value(ctrl.value)
            scale.set_size_request(210, -1)
            scale.set_valign(Gtk.Align.CENTER)

            val_lbl = Gtk.Label(label=str(ctrl.value), xalign=1)
            val_lbl.add_css_class("valor-num")
            val_lbl.set_valign(Gtk.Align.CENTER)

            scale.connect("value-changed", self._on_int_changed, ctrl, val_lbl)
            self._widgets.append((ctrl, scale, val_lbl))
            row.append(scale)
            row.append(val_lbl)

        return row

    def _find_ctrl(self, *names: str) -> WebcamControl | None:
        for name in names:
            ctrl = self._ctrl_by_name.get(name)
            if ctrl is not None:
                return ctrl
        return None

    def _set_row_sensitive(self, sensitive: bool, *names: str) -> None:
        for name in names:
            row = self._ctrl_rows.get(name)
            if row is not None:
                row.set_sensitive(sensitive)

    def _sync_control_sensitivity(self) -> None:
        wb_auto = self._find_ctrl("White Balance, Automatic", "White Balance Temperature, Auto")
        if wb_auto is not None:
            self._set_row_sensitive(not bool(wb_auto.value), "White Balance Temperature")

        exp_auto = self._find_ctrl("Auto Exposure", "Exposure, Auto")
        if exp_auto is not None:
            is_manual_exp = exp_auto.value == 1
            self._set_row_sensitive(
                is_manual_exp,
                "Exposure Time, Absolute",
                "Exposure (Absolute)",
            )

        focus_auto = self._find_ctrl("Focus, Automatic Continuous", "Focus, Auto")
        if focus_auto is not None:
            self._set_row_sensitive(not bool(focus_auto.value), "Focus, Absolute")

        zoom_ctrl = self._find_ctrl("Zoom, Absolute")
        if zoom_ctrl is not None:
            zoomed_in = zoom_ctrl.value > zoom_ctrl.minimum
            self._set_row_sensitive(zoomed_in, "Pan, Absolute", "Tilt, Absolute")

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        self._preview.set_svg(svg_c525(active=True, dark=self._dark))

    def _on_bool_changed(self, sw: Gtk.Switch, _pspec, ctrl: WebcamControl) -> None:
        if self._suppress:
            return
        val = 1 if sw.get_active() else 0
        try:
            set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
            ctrl.value = val
        except OSError as exc:
            self.on_notify(f"Não foi possível alterar {ctrl.name}: {exc.strerror}")
        self._sync_control_sensitivity()

    def _on_menu_changed(self, dd: Gtk.DropDown, _pspec, ctrl: WebcamControl, keys: List[int]) -> None:
        if self._suppress:
            return
        idx = dd.get_selected()
        if 0 <= idx < len(keys):
            val = keys[idx]
            try:
                set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
                ctrl.value = val
            except OSError as exc:
                self.on_notify(f"Não foi possível alterar {ctrl.name}: {exc.strerror}")
            self._sync_control_sensitivity()

    def _on_int_changed(self, scale: Gtk.Scale, ctrl: WebcamControl, val_lbl: Gtk.Label) -> None:
        if self._suppress:
            return
        val = int(round(scale.get_value()))
        val_lbl.set_label(str(val))
        try:
            set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
            ctrl.value = val
        except OSError:
            pass
        if ctrl.name == "Zoom, Absolute":
            self._sync_control_sensitivity()

    def _on_reset(self, _btn: Gtk.Button) -> None:
        reset_webcam_defaults(self.cam)
        self._suppress = True
        try:
            for ctrl, widget, val_lbl in self._widgets:
                if isinstance(widget, Gtk.Switch):
                    widget.set_active(bool(ctrl.default_value))
                elif isinstance(widget, Gtk.DropDown):
                    keys = sorted(ctrl.menu_items.keys())
                    if ctrl.default_value in keys:
                        widget.set_selected(keys.index(ctrl.default_value))
                elif isinstance(widget, Gtk.Scale):
                    widget.set_value(ctrl.default_value)
                    if val_lbl:
                        val_lbl.set_label(str(ctrl.default_value))
        finally:
            self._suppress = False
        self._sync_control_sensitivity()
        self.on_notify("Controles da Webcam C525 restaurados para o padrão.")
