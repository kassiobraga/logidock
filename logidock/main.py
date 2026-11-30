"""Ponto de entrada da aplicação GTK4 / Libadwaita LogiDock."""
from __future__ import annotations

import sys
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio

from . import APP_ID
from .window import LogiDockWindow


class LogiDockApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        style_mgr = Adw.StyleManager.get_default()
        style_mgr.set_color_scheme(Adw.ColorScheme.PREFER_DARK)

    def do_activate(self) -> None:
        win = self.props.active_window
        if not win:
            win = LogiDockWindow(self)
        win.present()


def main() -> int:
    app = LogiDockApplication()
    return app.run(sys.argv)
