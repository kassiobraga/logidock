"""Janela principal do LogiDock com NavigationSplitView."""
from __future__ import annotations

import os
from typing import Dict
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from . import APP_NAME, VERSION
from .backends.discovery import discover_all
from .ui.keyboard_page import KeyboardPage
from .ui.mouse_page import MousePage
from .ui.webcam_page import WebcamPage


class LogiDockWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app)
        self.set_title(APP_NAME)
        self.set_default_size(980, 680)
        self._load_css()

        self._pages: Dict[str, Gtk.Widget] = {}

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        self._split = Adw.NavigationSplitView()
        self._toast_overlay.set_child(self._split)

        # Sidebar
        sidebar_toolbar = Adw.ToolbarView()
        sidebar_header = Adw.HeaderBar()
        sidebar_header.set_title_widget(Adw.WindowTitle(title=APP_NAME, subtitle=f"v{VERSION}"))

        refresh_btn = Gtk.Button(icon_name="view-refresh-symbolic")
        refresh_btn.set_tooltip_text("Detectar periféricos novamente")
        refresh_btn.connect("clicked", lambda _b: self.refresh_devices())
        sidebar_header.pack_end(refresh_btn)
        sidebar_toolbar.add_top_bar(sidebar_header)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._listbox.add_css_class("navigation-sidebar")
        self._listbox.connect("row-selected", self._on_row_selected)

        scroller = Gtk.ScrolledWindow()
        scroller.set_child(self._listbox)
        sidebar_toolbar.set_content(scroller)

        sidebar_page = Adw.NavigationPage.new(sidebar_toolbar, "Dispositivos")
        self._split.set_sidebar(sidebar_page)

        # Content stack
        content_toolbar = Adw.ToolbarView()
        self._content_header = Adw.HeaderBar()
        self._content_title = Adw.WindowTitle(title="Dispositivos", subtitle="")
        self._content_header.set_title_widget(self._content_title)
        content_toolbar.add_top_bar(self._content_header)

        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        content_toolbar.set_content(self._stack)

        content_page = Adw.NavigationPage.new(content_toolbar, APP_NAME)
        self._split.set_content(content_page)

        self.refresh_devices()

    def _load_css(self) -> None:
        css_path = os.path.join(os.path.dirname(__file__), "ui", "style.css")
        if os.path.exists(css_path):
            provider = Gtk.CssProvider()
            provider.load_from_path(css_path)
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )

    def notify(self, message: str) -> None:
        self._toast_overlay.add_toast(Adw.Toast.new(message))

    def _add_sidebar_item(self, key: str, title: str, subtitle: str, icon_name: str, page: Gtk.Widget) -> None:
        row = Gtk.ListBoxRow()
        row.device_key = key  # type: ignore[attr-defined]
        row.device_title = title  # type: ignore[attr-defined]
        row.device_subtitle = subtitle  # type: ignore[attr-defined]

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(8)
        box.set_margin_end(8)

        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(24)
        box.append(icon)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        lbl = Gtk.Label(label=title, xalign=0)
        lbl.set_ellipsize(3)
        sub = Gtk.Label(label=subtitle, xalign=0)
        sub.add_css_class("dim-label")
        sub.add_css_class("caption")
        vbox.append(lbl)
        vbox.append(sub)
        box.append(vbox)

        row.set_child(box)
        self._listbox.append(row)
        self._stack.add_named(page, key)
        self._pages[key] = page

    def refresh_devices(self) -> None:
        while True:
            row = self._listbox.get_row_at_index(0)
            if row is None:
                break
            self._listbox.remove(row)

        for child in list(self._pages.values()):
            self._stack.remove(child)
        self._pages.clear()

        discovered = discover_all()

        for i, mouse in enumerate(discovered.mice):
            page = MousePage(mouse, self.notify)
            self._add_sidebar_item(f"mouse-{i}", mouse.name, "Mouse • ratbagd", "input-mouse-symbolic", page)

        if discovered.keyboard is not None:
            kb = discovered.keyboard
            page = KeyboardPage(kb, self.notify)
            self._add_sidebar_item("kb-g213", kb.name, "Teclado • HID++", "input-keyboard-symbolic", page)

        for i, cam in enumerate(discovered.webcams):
            page = WebcamPage(cam, self.notify)
            self._add_sidebar_item(f"cam-{i}", cam.name, f"Webcam • {cam.path}", "camera-web-symbolic", page)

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
            self._content_title.set_title("Sem dispositivos")
            self._content_title.set_subtitle("")

    def _on_row_selected(self, _lb: Gtk.ListBox, row: Gtk.ListBoxRow | None) -> None:
        if row is None:
            return
        key = getattr(row, "device_key", None)
        if key and key in self._pages:
            self._stack.set_visible_child_name(key)
            self._content_title.set_title(getattr(row, "device_title", APP_NAME))
            self._content_title.set_subtitle(getattr(row, "device_subtitle", ""))
