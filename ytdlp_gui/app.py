"""Adw.Application entry point for yt-dlp GUI."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, APP_NAME, __version__, config, i18n  # noqa: E402
from .window import MainWindow  # noqa: E402


class YtDlpGuiApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.settings = config.Settings()
        self.history = config.History()
        self.window: Optional[MainWindow] = None
        GLib.set_application_name(APP_NAME)
        GLib.set_prgname("yt-dlp-gui")

    # Adw.Application virtual methods
    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        i18n.set_language(i18n.resolve_language(self.settings.get("language")))
        self._load_css()
        self._setup_icons()

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])

    def do_activate(self) -> None:
        if self.window is None:
            self.window = MainWindow(self)
        self.window.present()

    def _load_css(self) -> None:
        css_path = Path(__file__).with_name("style.css")
        provider = Gtk.CssProvider()
        provider.load_from_path(str(css_path))
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def _setup_icons(self) -> None:
        display = Gdk.Display.get_default()
        icons_dir = Path(__file__).resolve().parent.parent / "data" / "icons"
        if display is not None and icons_dir.is_dir():
            Gtk.IconTheme.get_for_display(display).add_search_path(str(icons_dir))
        try:
            Gtk.Window.set_default_icon_name(APP_ID)
        except AttributeError:
            pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    app = YtDlpGuiApplication()
    return app.run(list(argv) if argv is not None else None)
