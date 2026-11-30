"""Janela principal do LogiDock — identidade visual da família Capture."""
from __future__ import annotations

from typing import Dict, List, Tuple
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from . import APP_NAME, VERSION
from .backends.discovery import discover_all
from .ui.keyboard_page import KeyboardPage
from .ui.mouse_page import MousePage
from .ui.silhouettes import SvgPreview, svg_brand_mark, svg_mini_icon
from .ui.theme import apply_theme, save_dark_pref
from .ui.webcam_page import WebcamPage


class LogiDockWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, dark: bool = True):
        super().__init__(application=app)
        self._dark = dark
        self.set_title(APP_NAME)
        self.set_default_size(1120, 760)
        self.set_size_request(860, 520)

        self._pages: Dict[str, Gtk.Widget] = {}
        self._sidebar_icons: List[Tuple[str, str, SvgPreview]] = []
        self._active_key: str = ""

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        root_toolbar = Adw.ToolbarView()
        self._toast_overlay.set_child(root_toolbar)

        # Flat Capture-style HeaderBar
        header = Adw.HeaderBar()
        header.set_show_title(False)

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title_box.set_margin_start(4)

        self._brand_icon = SvgPreview(
            svg_brand_mark(self._dark),
            content_width=24,
            content_height=24,
        )
        self._brand_icon.set_valign(Gtk.Align.CENTER)
        title_box.append(self._brand_icon)

        wordmark = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        wordmark.set_valign(Gtk.Align.CENTER)
        logi_lbl = Gtk.Label(label="Logi")
        logi_lbl.add_css_class("titulo-app")
        dock_lbl = Gtk.Label(label="Dock")
        dock_lbl.add_css_class("titulo-app-accent")
        wordmark.append(logi_lbl)
        wordmark.append(dock_lbl)
        title_box.append(wordmark)

        header.pack_start(title_box)

        self._theme_btn = Gtk.Button()
        self._theme_btn.set_tooltip_text("Alternar tema Escuro / Claro")
        self._theme_btn.connect("clicked", self._on_toggle_theme)
        self._sync_theme_btn_icon()
        header.pack_end(self._theme_btn)

        refresh_btn = Gtk.Button(icon_name="view-refresh-symbolic")
        refresh_btn.set_tooltip_text("Detectar periféricos novamente")
        refresh_btn.connect("clicked", lambda _b: self.refresh_devices())
        header.pack_end(refresh_btn)

        root_toolbar.add_top_bar(header)

        # Main split layout: sleek 236px sidebar + graphite canvas
        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        root_toolbar.set_content(body)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        sidebar.add_css_class("sidebar-panel")
        sidebar.set_size_request(236, -1)

        sec_lbl = Gtk.Label(label="PERIFÉRICOS", xalign=0)
        sec_lbl.add_css_class("subtitulo-discreto")
        sec_lbl.set_margin_top(14)
        sec_lbl.set_margin_bottom(4)
        sec_lbl.set_margin_start(16)
        sidebar.append(sec_lbl)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._listbox.add_css_class("device-nav")
        self._listbox.connect("row-selected", self._on_row_selected)

        side_scroll = Gtk.ScrolledWindow()
        side_scroll.set_vexpand(True)
        side_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        side_scroll.set_child(self._listbox)
        sidebar.append(side_scroll)

        footer = Gtk.Label(label=f"Família Capture · v{VERSION}", xalign=0)
        footer.add_css_class("subtitulo-discreto")
        footer.set_margin_start(16)
        footer.set_margin_bottom(12)
        footer.set_margin_top(6)
        sidebar.append(footer)

        body.append(sidebar)

        # Right canvas
        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._stack.set_transition_duration(140)
        self._stack.set_hexpand(True)
        self._stack.set_vexpand(True)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(980)
        clamp.set_margin_top(20)
        clamp.set_margin_bottom(20)
        clamp.set_margin_start(22)
        clamp.set_margin_end(22)
        clamp.set_hexpand(True)
        clamp.set_vexpand(True)
        clamp.set_child(self._stack)

        body.append(clamp)

        self.refresh_devices()

    def _sync_theme_btn_icon(self) -> None:
        if self._dark:
            self._theme_btn.set_icon_name("weather-clear-symbolic")
            self._theme_btn.set_tooltip_text("Mudar para tema Claro")
        else:
            self._theme_btn.set_icon_name("weather-clear-night-symbolic")
            self._theme_btn.set_tooltip_text("Mudar para tema Escuro")

    def _on_toggle_theme(self, _btn: Gtk.Button) -> None:
        self._dark = not self._dark
        apply_theme(self._dark)
        save_dark_pref(self._dark)
        self._sync_theme_btn_icon()
        self._brand_icon.set_svg(svg_brand_mark(self._dark))
        for key, kind, preview in self._sidebar_icons:
            preview.set_svg(svg_mini_icon(kind, dark=self._dark, active=(key == self._active_key)))
        for page in self._pages.values():
            if hasattr(page, "set_dark"):
                page.set_dark(self._dark)  # type: ignore[attr-defined]

    def notify(self, message: str) -> None:
        self._toast_overlay.add_toast(Adw.Toast.new(message))

    def _add_sidebar_item(
        self,
        key: str,
        kind: str,
        title: str,
        subtitle: str,
        page: Gtk.Widget,
        scrollable: bool = False,
    ) -> None:
        row = Gtk.ListBoxRow()
        row.device_key = key  # type: ignore[attr-defined]

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_valign(Gtk.Align.CENTER)

        mini = SvgPreview(
            svg_mini_icon(kind, dark=self._dark, active=False),
            content_width=28,
            content_height=28,
        )
        mini.set_valign(Gtk.Align.CENTER)
        box.append(mini)
        self._sidebar_icons.append((key, kind, mini))

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        vbox.set_hexpand(True)

        lbl = Gtk.Label(label=title, xalign=0)
        lbl.add_css_class("titulo-secao")
        lbl.set_ellipsize(3)
        vbox.append(lbl)

        sub = Gtk.Label(label=subtitle, xalign=0)
        sub.add_css_class("subtitulo-discreto")
        sub.set_ellipsize(3)
        vbox.append(sub)

        box.append(vbox)
        row.set_child(box)

        self._listbox.append(row)
        if scrollable:
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.set_hexpand(True)
            scroll.set_vexpand(True)
            scroll.set_child(page)
            self._stack.add_named(scroll, key)
        else:
            self._stack.add_named(page, key)
        self._pages[key] = page

    def refresh_devices(self) -> None:
        while True:
            row = self._listbox.get_row_at_index(0)
            if row is None:
                break
            self._listbox.remove(row)

        while child := self._stack.get_first_child():
            self._stack.remove(child)
        self._pages.clear()
        self._sidebar_icons.clear()
        self._active_key = ""

        discovered = discover_all()

        for i, mouse in enumerate(discovered.mice):
            active_dpi = next((r.dpi for r in mouse.resolutions if r.is_active and r.dpi > 0), 1600)
            page = MousePage(mouse, self._dark, self.notify)
            self._add_sidebar_item(
                f"mouse-{i}",
                "mouse",
                mouse.name,
                f"{active_dpi} DPI · {mouse.report_rate} Hz",
                page,
                scrollable=False,
            )

        if discovered.keyboard is not None:
            kb = discovered.keyboard
            page = KeyboardPage(kb, self._dark, self.notify)
            status = "5 zonas RGB" if kb.writable else "Precisa regra udev"
            self._add_sidebar_item("kb-g213", "keyboard", kb.name, status, page, scrollable=True)

        for i, cam in enumerate(discovered.webcams):
            page = WebcamPage(cam, self._dark, self.notify)
            self._add_sidebar_item(
                f"cam-{i}",
                "webcam",
                cam.name,
                f"{len(cam.controls)} controles",
                page,
                scrollable=False,
            )

        first = self._listbox.get_row_at_index(0)
        if first is not None:
            self._listbox.select_row(first)
        else:
            empty = Adw.StatusPage(
                icon_name="dialog-information-symbolic",
                title="Nenhum periférico detectado",
                description="Conecte seu mouse, teclado ou webcam Logitech e clique em Atualizar.",
            )
            self._stack.add_named(empty, "empty")
            self._pages["empty"] = empty
            self._stack.set_visible_child_name("empty")

    def _on_row_selected(self, _lb: Gtk.ListBox, row: Gtk.ListBoxRow | None) -> None:
        if row is None:
            return
        key = getattr(row, "device_key", None)
        if key and key in self._pages:
            self._active_key = key
            self._stack.set_visible_child_name(key)
            for item_key, kind, preview in self._sidebar_icons:
                preview.set_svg(svg_mini_icon(kind, dark=self._dark, active=(item_key == key)))
