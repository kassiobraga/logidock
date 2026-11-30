"""Ponto de entrada da aplicação GTK4 / Libadwaita LogiDock."""
from __future__ import annotations

import sys
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio

from . import APP_ID
from .ui.theme import apply_theme, load_dark_pref
from .window import LogiDockWindow


class LogiDockApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self._dark = True

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        self._dark = load_dark_pref()
        apply_theme(self._dark)

    def do_activate(self) -> None:
        win = self.props.active_window
        if not win:
            win = LogiDockWindow(self, dark=self._dark)
        win.present()


def main() -> int:
    app = LogiDockApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
