"""Página de controles V4L2 da Webcam Logitech (ex: HD Webcam C525)."""
from __future__ import annotations

from typing import Callable, List, Tuple
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from ..backends.v4l2_webcam import (
    V4L2_CTRL_TYPE_BOOLEAN,
    V4L2_CTRL_TYPE_INTEGER,
    V4L2_CTRL_TYPE_MENU,
    WebcamControl,
    WebcamDevice,
    reset_webcam_defaults,
    set_webcam_control,
)

CTRL_LABELS_PT = {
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


class WebcamPage(Adw.PreferencesPage):
    def __init__(self, cam: WebcamDevice, on_notify: Callable[[str], None]):
        super().__init__()
        self.cam = cam
        self.on_notify = on_notify
        self._widgets: List[Tuple[WebcamControl, Gtk.Widget]] = []
        self._suppress = False

        # Hero
        hero_group = Adw.PreferencesGroup()
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hero.add_css_class("device-hero")

        icon = Gtk.Image.new_from_icon_name("camera-web-symbolic")
        icon.set_pixel_size(44)
        hero.append(icon)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        text_box.set_hexpand(True)
        title = Gtk.Label(label=cam.name, xalign=0)
        title.add_css_class("device-title")
        subtitle = Gtk.Label(
            label=f"Dispositivo: {cam.path}  •  Driver: {cam.driver}  •  {len(cam.controls)} controles V4L2",
            xalign=0,
        )
        subtitle.add_css_class("device-subtitle")
        text_box.append(title)
        text_box.append(subtitle)
        hero.append(text_box)

        reset_btn = Gtk.Button(label="Restaurar padrões")
        reset_btn.set_valign(Gtk.Align.CENTER)
        reset_btn.connect("clicked", self._on_reset)
        hero.append(reset_btn)

        hero_group.add(hero)
        self.add(hero_group)

        # Controls group
        ctrl_group = Adw.PreferencesGroup(
            title="Controles de Imagem (Tempo Real)",
            description="As alterações são aplicadas ao vivo mesmo com a câmera aberta no Meet, Teams ou OBS.",
        )

        for ctrl in cam.controls:
            label = CTRL_LABELS_PT.get(ctrl.name, ctrl.name)
            if ctrl.ctrl_type == V4L2_CTRL_TYPE_BOOLEAN:
                row = Adw.SwitchRow(title=label, subtitle=ctrl.name if label != ctrl.name else "")
                row.set_active(bool(ctrl.value))
                row.connect("notify::active", self._on_bool_changed, ctrl)
                self._widgets.append((ctrl, row))
                ctrl_group.add(row)

            elif ctrl.ctrl_type == V4L2_CTRL_TYPE_MENU and ctrl.menu_items:
                keys = sorted(ctrl.menu_items.keys())
                labels = [ctrl.menu_items[k] for k in keys]
                row = Adw.ComboRow(title=label, subtitle=ctrl.name if label != ctrl.name else "")
                row.set_model(Gtk.StringList.new(labels))
                if ctrl.value in keys:
                    row.set_selected(keys.index(ctrl.value))
                row.connect("notify::selected", self._on_menu_changed, ctrl, keys)
                self._widgets.append((ctrl, row))
                ctrl_group.add(row)

            elif ctrl.ctrl_type == V4L2_CTRL_TYPE_INTEGER:
                row = Adw.ActionRow(title=label, subtitle=f"Padrão: {ctrl.default_value}")
                val_lbl = Gtk.Label(label=str(ctrl.value))
                val_lbl.add_css_class("dpi-value")
                val_lbl.set_valign(Gtk.Align.CENTER)

                scale = Gtk.Scale.new_with_range(
                    Gtk.Orientation.HORIZONTAL, ctrl.minimum, ctrl.maximum, ctrl.step
                )
                scale.set_value(ctrl.value)
                scale.set_size_request(190, -1)
                scale.set_valign(Gtk.Align.CENTER)
                scale.connect("value-changed", self._on_int_changed, ctrl, val_lbl)

                row.add_suffix(scale)
                row.add_suffix(val_lbl)
                self._widgets.append((ctrl, scale))
                ctrl_group.add(row)

        self.add(ctrl_group)

    def _on_bool_changed(self, row: Adw.SwitchRow, _pspec, ctrl: WebcamControl) -> None:
        if self._suppress:
            return
        val = 1 if row.get_active() else 0
        try:
            set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
            ctrl.value = val
        except OSError as exc:
            self.on_notify(f"Não foi possível alterar {ctrl.name}: {exc.strerror}")

    def _on_menu_changed(self, row: Adw.ComboRow, _pspec, ctrl: WebcamControl, keys: List[int]) -> None:
        if self._suppress:
            return
        idx = row.get_selected()
        if 0 <= idx < len(keys):
            val = keys[idx]
            try:
                set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
                ctrl.value = val
            except OSError as exc:
                self.on_notify(f"Não foi possível alterar {ctrl.name}: {exc.strerror}")

    def _on_int_changed(self, scale: Gtk.Scale, ctrl: WebcamControl, val_lbl: Gtk.Label) -> None:
        if self._suppress:
            return
        val = int(round(scale.get_value()))
        val_lbl.set_label(str(val))
        try:
            set_webcam_control(self.cam.path, ctrl.ctrl_id, val)
            ctrl.value = val
        except OSError:
            # Controles manuais (ex: exposicao/foco) podem exigir desativar o modo automatico antes
            pass

    def _on_reset(self, _btn: Gtk.Button) -> None:
        reset_webcam_defaults(self.cam)
        self._suppress = True
        try:
            for ctrl, widget in self._widgets:
                if isinstance(widget, Adw.SwitchRow):
                    widget.set_active(bool(ctrl.default_value))
                elif isinstance(widget, Adw.ComboRow):
                    keys = sorted(ctrl.menu_items.keys())
                    if ctrl.default_value in keys:
                        widget.set_selected(keys.index(ctrl.default_value))
                elif isinstance(widget, Gtk.Scale):
                    widget.set_value(ctrl.default_value)
        finally:
            self._suppress = False
        self.on_notify("Controles da webcam restaurados para o padrão.")
