"""Main window: soft, card-based GTK4/libadwaita interface for yt-dlp."""

from __future__ import annotations

import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from . import APP_ID, __version__, backend, config, i18n  # noqa: E402
from .i18n import tr  # noqa: E402
from .sites_window import SupportedSitesWindow  # noqa: E402

SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")
BARE_HOST_RE = re.compile(r"^[\w.-]+\.[a-zA-Z]{2,}(?:[/?#].*)?$")


def format_duration(seconds: Any) -> str:
    try:
        total = int(float(seconds))
    except (TypeError, ValueError):
        return ""
    if total <= 0:
        return ""
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def shorten_path(path: str) -> str:
    home = str(Path.home())
    if path == home:
        return "~"
    if path.startswith(home + os.sep):
        return "~" + path[len(home) :]
    return path


def format_time(timestamp: Any) -> str:
    try:
        value = time.localtime(int(timestamp))
    except (TypeError, ValueError, OSError):
        return ""
    now = time.localtime()
    if (value.tm_year, value.tm_yday) == (now.tm_year, now.tm_yday):
        return time.strftime("%H:%M", value)
    return time.strftime("%d.%m", value)


class MainWindow(Adw.ApplicationWindow):
    """The single application window."""

    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app)
        self.settings: config.Settings = app.settings
        self.history_store: config.History = app.history
        self.has_ffmpeg = backend.has_ffmpeg()

        # Persistent yt-dlp info
        self.ytdlp_path: Optional[str] = backend.find_ytdlp()
        self.ytdlp_version: Optional[str] = backend.ytdlp_version(self.ytdlp_path)
        self.latest_version: Optional[str] = None

        # UI state that survives a language rebuild
        self._url_text = ""
        self._url_error = ""
        self._current_info: Optional[dict[str, Any]] = None
        self._info_url: Optional[str] = None
        self._info_loading = False
        self._info_generation = 0
        self._quality_options: list[backend.QualityOption] = backend.build_quality_options({})
        self._quality_id: str = str(self.settings.get("quality_id", "best"))
        self._thumbnail_texture: Optional[Gdk.Texture] = None
        self._thumb_generation = 0

        # Download state
        self._downloading = False
        self._cancel_requested = False
        self._download_proc: Optional[subprocess.Popen[str]] = None
        self._download_path: Optional[str] = None
        self._download_out_dir: Optional[str] = None
        self._download_cmd: Optional[list[str]] = None
        self._download_retries_left = 0
        self._download_retry_total = 0
        self._retry_source_id: Optional[int] = None

        # Update state
        self._checking_update = False
        self._updating = False
        self._update_message: Optional[tuple[str, str]] = None  # (kind, text)
        self._update_progress = 0.0
        self._update_progress_text = ""

        self._building = False
        self._closed = False
        self.sites_window: Optional[SupportedSitesWindow] = None

        self.connect("close-request", self._on_close_request)
        self._build_ui()
        self._refresh_history()
        # Check for a newer yt-dlp quietly in the background.
        self._check_updates(auto=True)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        self._building = True
        self.set_title(tr("app.title"))
        self.set_default_size(1120, 860)
        self.set_size_request(960, 700)

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(self._build_headerbar())

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.add_css_class("pad-0")

        clamp = Adw.Clamp()
        clamp.set_maximum_size(1180)
        clamp.set_tightening_threshold(900)
        clamp.set_child(self._build_page())
        scroller.set_child(clamp)
        toolbar.set_content(scroller)

        self.toast_overlay = Adw.ToastOverlay()
        self.toast_overlay.set_child(toolbar)
        self.set_content(self.toast_overlay)

        self.url_entry.set_text(self._url_text)
        self._building = False
        self._apply_built_state()
        self._refresh_controls()

    def _build_headerbar(self) -> Adw.HeaderBar:
        header = Adw.HeaderBar()
        header.add_css_class("app-headerbar")

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        title_box.set_valign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name(APP_ID)
        icon.set_pixel_size(26)
        title_box.append(icon)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        name = Gtk.Label(label=tr("app.title"))
        name.add_css_class("header-title")
        name.set_xalign(0)
        texts.append(name)
        version = Gtk.Label(label=f"v{__version__}")
        version.add_css_class("header-sub")
        version.set_xalign(0)
        texts.append(version)
        title_box.append(texts)
        header.set_title_widget(title_box)

        choice = str(self.settings.get("language", "system"))
        if choice not in i18n.LANGUAGE_CHOICES:
            choice = "system"
        self.lang_dropdown = Gtk.DropDown.new_from_strings(
            [i18n.language_label(code) for code in i18n.LANGUAGE_CHOICES]
        )
        self.lang_dropdown.add_css_class("pill-drop")
        self.lang_dropdown.set_valign(Gtk.Align.CENTER)
        self.lang_dropdown.set_tooltip_text(tr("settings.language"))
        self.lang_dropdown.set_selected(list(i18n.LANGUAGE_CHOICES).index(choice))
        self.lang_dropdown.connect("notify::selected", self._on_language_changed)
        header.pack_end(self.lang_dropdown)
        return header

    def _build_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        page.add_css_class("page")

        columns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)
        columns.set_homogeneous(False)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        left.set_hexpand(True)
        left.append(self._build_download_card())
        left.append(self._build_history_card())

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        right.set_size_request(320, -1)
        right.set_valign(Gtk.Align.START)
        right.append(self._build_ytdlp_card())
        right.append(self._build_settings_card())
        right.append(self._build_tip_card())

        columns.append(left)
        columns.append(right)
        page.append(columns)
        return page

    def _build_download_card(self) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("card")

        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        title = Gtk.Label(label=tr("section.download.title"))
        title.add_css_class("section-title")
        title.set_xalign(0)
        heading.append(title)
        subtitle = Gtk.Label(label=tr("section.download.subtitle"))
        subtitle.add_css_class("section-subtitle")
        subtitle.set_xalign(0)
        subtitle.set_wrap(True)
        heading.append(subtitle)
        card.append(heading)

        # URL row
        url_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        url_row.set_valign(Gtk.Align.CENTER)

        self.url_entry = Gtk.Entry()
        self.url_entry.add_css_class("entry-pill")
        self.url_entry.set_hexpand(True)
        self.url_entry.set_placeholder_text(tr("url.placeholder"))
        self.url_entry.connect("changed", self._on_url_changed)
        self.url_entry.connect("activate", self._on_check_clicked)
        url_row.append(self.url_entry)

        self.paste_button = Gtk.Button.new_from_icon_name("edit-paste-symbolic")
        self.paste_button.add_css_class("btn-circle")
        self.paste_button.set_tooltip_text(tr("url.paste_tooltip"))
        self.paste_button.set_valign(Gtk.Align.CENTER)
        self.paste_button.connect("clicked", self._on_paste_clicked)
        url_row.append(self.paste_button)

        self.check_button = Gtk.Button.new_with_label(tr("url.check"))
        self.check_button.add_css_class("btn-dark")
        self.check_button.set_tooltip_text(tr("url.check_tooltip"))
        self.check_button.set_valign(Gtk.Align.CENTER)
        self.check_button.connect("clicked", self._on_check_clicked)
        url_row.append(self.check_button)
        card.append(url_row)

        self.url_error_label = Gtk.Label()
        self.url_error_label.add_css_class("status-error")
        self.url_error_label.set_wrap(True)
        self.url_error_label.set_xalign(0)
        self.url_error_label.set_visible(False)
        card.append(self.url_error_label)

        # Dark preview / hero card
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        hero.add_css_class("hero-card")

        hero_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        hero_text.set_hexpand(True)

        self.hero_badge = Gtk.Label(label="yt-dlp")
        self.hero_badge.add_css_class("tag")
        self.hero_badge.set_halign(Gtk.Align.START)
        hero_text.append(self.hero_badge)

        self.hero_title = Gtk.Label()
        self.hero_title.add_css_class("hero-title")
        self.hero_title.set_wrap(True)
        self.hero_title.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.hero_title.set_xalign(0)
        self.hero_title.set_hexpand(True)
        hero_text.append(self.hero_title)

        self.hero_sub = Gtk.Label()
        self.hero_sub.add_css_class("hero-subtitle")
        self.hero_sub.set_wrap(True)
        self.hero_sub.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.hero_sub.set_xalign(0)
        hero_text.append(self.hero_sub)
        hero.append(hero_text)

        self.thumb = Gtk.Picture()
        self.thumb.add_css_class("thumb")
        self.thumb.set_size_request(92, 92)
        self.thumb.set_content_fit(Gtk.ContentFit.COVER)
        self.thumb.set_can_shrink(True)
        self.thumb.set_valign(Gtk.Align.CENTER)
        self.thumb.set_visible(False)
        hero.append(self.thumb)
        card.append(hero)

        # Quality + folder row
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        quality_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        quality_col.set_size_request(178, -1)
        q_label = Gtk.Label(label=tr("quality.label"))
        q_label.add_css_class("caption")
        q_label.set_xalign(0)
        quality_col.append(q_label)
        self.quality_dropdown = Gtk.DropDown.new_from_strings(
            [tr("quality.best"), tr("quality.audio")]
        )
        self.quality_dropdown.add_css_class("pill-drop")
        self.quality_dropdown.connect("notify::selected", self._on_quality_changed)
        quality_col.append(self.quality_dropdown)
        controls.append(quality_col)

        folder_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        folder_col.set_hexpand(True)
        f_label = Gtk.Label(label=tr("folder.label"))
        f_label.add_css_class("caption")
        f_label.set_xalign(0)
        folder_col.append(f_label)

        folder_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        folder_box.add_css_class("folder-box")
        folder_icon = Gtk.Image.new_from_icon_name("folder-symbolic")
        folder_icon.set_pixel_size(16)
        folder_icon.set_valign(Gtk.Align.CENTER)
        folder_box.append(folder_icon)
        self.folder_label = Gtk.Label()
        self.folder_label.set_hexpand(True)
        self.folder_label.set_xalign(0)
        self.folder_label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.folder_label.set_valign(Gtk.Align.CENTER)
        folder_box.append(self.folder_label)
        self.choose_folder_button = Gtk.Button.new_with_label(tr("folder.choose"))
        self.choose_folder_button.add_css_class("btn-light")
        self.choose_folder_button.set_valign(Gtk.Align.CENTER)
        self.choose_folder_button.connect("clicked", self._on_choose_folder)
        folder_box.append(self.choose_folder_button)
        folder_col.append(folder_box)
        controls.append(folder_col)
        card.append(controls)

        # Download progress box
        self.download_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.download_box.set_visible(False)
        self.download_progress = Gtk.ProgressBar()
        self.download_progress.add_css_class("dark-progress")
        self.download_progress.set_show_text(False)
        self.download_box.append(self.download_progress)

        self.download_status_label = Gtk.Label()
        self.download_status_label.add_css_class("status-muted")
        self.download_status_label.set_xalign(0)
        self.download_status_label.set_wrap(True)
        self.download_status_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.download_box.append(self.download_status_label)

        self.download_detail_label = Gtk.Label()
        self.download_detail_label.add_css_class("status-muted")
        self.download_detail_label.set_xalign(0)
        self.download_detail_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.download_detail_label.set_visible(False)
        self.download_box.append(self.download_detail_label)

        self.download_hint_label = Gtk.Label()
        self.download_hint_label.add_css_class("status-muted")
        self.download_hint_label.set_xalign(0)
        self.download_hint_label.set_wrap(True)
        self.download_hint_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.download_hint_label.set_visible(False)
        self.download_box.append(self.download_hint_label)
        card.append(self.download_box)

        # Primary action row
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.download_button = Gtk.Button.new_with_label(tr("download.button"))
        self.download_button.add_css_class("btn-dark")
        self.download_button.add_css_class("btn-cta")
        self.download_button.set_hexpand(True)
        self.download_button.connect("clicked", self._on_download_clicked)
        actions.append(self.download_button)

        self.open_folder_button = Gtk.Button.new_with_label(tr("download.open_folder"))
        self.open_folder_button.add_css_class("btn-light")
        self.open_folder_button.set_valign(Gtk.Align.CENTER)
        self.open_folder_button.set_visible(False)
        self.open_folder_button.connect("clicked", self._on_open_folder)
        actions.append(self.open_folder_button)
        card.append(actions)
        return card

    def _build_history_card(self) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        card.add_css_class("card")
        card.add_css_class("card-tight")
        title = Gtk.Label(label=tr("history.title"))
        title.add_css_class("card-title")
        title.set_xalign(0)
        card.append(title)
        self.history_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.append(self.history_list)
        return card

    def _build_ytdlp_card(self) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.add_css_class("card")
        card.add_css_class("card-tight")

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        bubble = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        bubble.add_css_class("icon-bubble")
        bubble.set_valign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name("folder-download-symbolic")
        icon.set_pixel_size(20)
        icon.set_halign(Gtk.Align.CENTER)
        icon.set_valign(Gtk.Align.CENTER)
        bubble.append(icon)
        top.append(bubble)

        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        heading.set_valign(Gtk.Align.CENTER)
        title = Gtk.Label(label=tr("ytdlp.card.title"))
        title.add_css_class("card-title")
        title.set_xalign(0)
        heading.append(title)
        sub = Gtk.Label(label=tr("ytdlp.card.subtitle"))
        sub.add_css_class("card-sub")
        sub.set_xalign(0)
        sub.set_wrap(True)
        heading.append(sub)
        top.append(heading)
        card.append(top)

        versions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        versions.set_homogeneous(True)

        installed_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        installed_box.add_css_class("soft-box")
        installed_caption = Gtk.Label(label=tr("ytdlp.version.installed"))
        installed_caption.add_css_class("caption")
        installed_caption.set_xalign(0)
        installed_box.append(installed_caption)
        self.installed_value_label = Gtk.Label(label="—")
        self.installed_value_label.add_css_class("stat-value")
        self.installed_value_label.set_xalign(0)
        self.installed_value_label.set_ellipsize(Pango.EllipsizeMode.END)
        installed_box.append(self.installed_value_label)
        versions.append(installed_box)

        latest_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        latest_box.add_css_class("soft-box")
        latest_caption = Gtk.Label(label=tr("ytdlp.version.latest"))
        latest_caption.add_css_class("caption")
        latest_caption.set_xalign(0)
        latest_box.append(latest_caption)
        self.latest_value_label = Gtk.Label(label="—")
        self.latest_value_label.add_css_class("stat-value")
        self.latest_value_label.set_xalign(0)
        self.latest_value_label.set_ellipsize(Pango.EllipsizeMode.END)
        latest_box.append(self.latest_value_label)
        versions.append(latest_box)
        card.append(versions)

        self.update_status_label = Gtk.Label()
        self.update_status_label.add_css_class("status-muted")
        self.update_status_label.set_xalign(0)
        self.update_status_label.set_wrap(True)
        self.update_status_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        card.append(self.update_status_label)

        self.update_progress = Gtk.ProgressBar()
        self.update_progress.add_css_class("dark-progress")
        self.update_progress.set_show_text(False)
        self.update_progress.set_visible(False)
        card.append(self.update_progress)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.check_update_button = Gtk.Button.new_with_label(tr("ytdlp.update.check"))
        self.check_update_button.add_css_class("btn-light")
        self.check_update_button.set_hexpand(True)
        self.check_update_button.connect("clicked", self._on_check_update_clicked)
        buttons.append(self.check_update_button)

        self.update_action_button = Gtk.Button.new_with_label(tr("ytdlp.update.update"))
        self.update_action_button.add_css_class("btn-dark")
        self.update_action_button.set_visible(False)
        self.update_action_button.connect("clicked", self._on_update_action_clicked)
        buttons.append(self.update_action_button)
        card.append(buttons)
        return card

    def _build_settings_card(self) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        card.add_css_class("card")
        card.add_css_class("card-tight")
        title = Gtk.Label(label=tr("settings.title"))
        title.add_css_class("card-title")
        title.set_xalign(0)
        card.append(title)

        label = Gtk.Label(label=tr("cookies.label"))
        label.add_css_class("caption")
        label.set_xalign(0)
        card.append(label)

        self.cookie_values = ["none"] + list(config.COOKIE_BROWSERS) + ["file"]
        cookie_names = (
            [tr("cookies.none")]
            + [name.capitalize() for name in config.COOKIE_BROWSERS]
            + [tr("cookies.file")]
        )
        self.cookie_dropdown = Gtk.DropDown.new_from_strings(cookie_names)
        self.cookie_dropdown.add_css_class("pill-drop")
        current_cookie = str(self.settings.get("cookie_browser", "chrome"))
        if current_cookie not in self.cookie_values:
            current_cookie = "chrome"
        self.cookie_dropdown.set_selected(self.cookie_values.index(current_cookie))
        self.cookie_dropdown.connect("notify::selected", self._on_cookie_changed)
        card.append(self.cookie_dropdown)

        self.cookies_file_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.cookies_file_box.add_css_class("folder-box")
        self.cookies_file_label = Gtk.Label()
        self.cookies_file_label.set_hexpand(True)
        self.cookies_file_label.set_xalign(0)
        self.cookies_file_label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.cookies_file_box.append(self.cookies_file_label)
        self.choose_cookies_button = Gtk.Button.new_with_label(tr("cookies.choose_file"))
        self.choose_cookies_button.add_css_class("btn-light")
        self.choose_cookies_button.set_valign(Gtk.Align.CENTER)
        self.choose_cookies_button.connect("clicked", self._on_choose_cookies_file)
        self.cookies_file_box.append(self.choose_cookies_button)
        card.append(self.cookies_file_box)

        self.cookies_hint_label = Gtk.Label(label=tr("cookies.hint"))
        self.cookies_hint_label.add_css_class("status-muted")
        self.cookies_hint_label.set_xalign(0)
        self.cookies_hint_label.set_wrap(True)
        self.cookies_hint_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        card.append(self.cookies_hint_label)
        return card

    def _build_tip_card(self) -> Gtk.Widget:
        tip = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        tip.add_css_class("tip-card")
        title = Gtk.Label(label=tr("tip.title"))
        title.add_css_class("tip-title")
        title.set_xalign(0)
        tip.append(title)
        text = Gtk.Label(label=tr("tip.text"))
        text.add_css_class("tip-text")
        text.set_xalign(0)
        text.set_wrap(True)
        text.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        tip.append(text)
        self.sites_button = Gtk.Button.new_with_label(tr("tip.button"))
        self.sites_button.add_css_class("btn-on-dark")
        self.sites_button.set_halign(Gtk.Align.START)
        self.sites_button.set_margin_top(4)
        self.sites_button.connect("clicked", self._on_open_sites_clicked)
        tip.append(self.sites_button)
        return tip

    # -------------------------------------------------------- built-in state

    def _apply_built_state(self) -> None:
        folder = self.settings.download_dir()
        self.folder_label.set_label(shorten_path(folder))
        self.folder_label.set_tooltip_text(folder)

        if self._url_error:
            self._show_url_error(self._url_error)
        else:
            self._hide_url_error()

        if self._info_loading:
            self._set_hero_checking()
            self._populate_qualities(self._quality_options, self._quality_id)
        elif self._current_info and self._info_url == self._url_text.strip():
            self._set_hero_info(self._current_info)
            self._populate_qualities(self._quality_options, self._quality_id)
            if self._thumbnail_texture is not None:
                self.thumb.set_paintable(self._thumbnail_texture)
                self.thumb.set_visible(True)
            else:
                thumb_url = self._current_info.get("thumbnail")
                if thumb_url:
                    self._load_thumbnail(str(thumb_url))
        else:
            self._set_hero_empty()
            self._populate_qualities(self._quality_options, self._quality_id)

        self._update_cookies_ui()
        self._refresh_ytdlp_ui()

    # ----------------------------------------------------------- hero states

    def _set_hero_empty(self) -> None:
        self.hero_badge.set_label("yt-dlp")
        self.hero_title.set_label(tr("hero.empty.title"))
        self.hero_sub.set_label(tr("hero.empty.subtitle"))
        self.thumb.set_visible(False)

    def _set_hero_checking(self) -> None:
        self.hero_badge.set_label("yt-dlp")
        self.hero_title.set_label(tr("hero.checking.title"))
        self.hero_sub.set_label(tr("hero.checking.subtitle"))
        self.thumb.set_visible(False)

    def _set_hero_info(self, info: dict[str, Any]) -> None:
        extractor = str(info.get("extractor_key") or info.get("extractor") or "yt-dlp")
        self.hero_badge.set_label(extractor.upper())
        title = str(info.get("title") or info.get("id") or "Video")
        self.hero_title.set_label(title)
        parts: list[str] = []
        uploader = info.get("uploader") or info.get("channel") or info.get("creator")
        if uploader:
            parts.append(tr("hero.by", uploader=str(uploader)))
        duration = format_duration(info.get("duration"))
        if duration:
            parts.append(duration)
        self.hero_sub.set_label(" · ".join(parts) or " ")
        if self._thumbnail_texture is not None:
            self.thumb.set_paintable(self._thumbnail_texture)
            self.thumb.set_visible(True)
        else:
            self.thumb.set_visible(False)

    def _load_thumbnail(self, url: str) -> None:
        self._thumb_generation += 1
        generation = self._thumb_generation

        def worker() -> None:
            try:
                data = backend.fetch_thumbnail(url)
            except Exception:
                return
            GLib.idle_add(self._on_thumbnail_loaded, generation, data)

        threading.Thread(target=worker, daemon=True).start()

    def _on_thumbnail_loaded(self, generation: int, data: bytes) -> bool:
        if self._closed or generation != self._thumb_generation:
            return False
        try:
            texture = Gdk.Texture.new_from_bytes(GLib.Bytes.new(data))
        except Exception:
            return False
        self._thumbnail_texture = texture
        if self._current_info is not None:
            self.thumb.set_paintable(texture)
            self.thumb.set_visible(True)
        return False

    # --------------------------------------------------------------- errors

    def _show_url_error(self, message: str) -> None:
        self._url_error = message
        self.url_error_label.set_label(message)
        self.url_error_label.set_visible(True)

    def _hide_url_error(self) -> None:
        self._url_error = ""
        self.url_error_label.set_visible(False)

    def _toast(self, message: str) -> None:
        if self._closed:
            return
        toast = Adw.Toast.new(message)
        toast.set_timeout(4)
        self.toast_overlay.add_toast(toast)

    # --------------------------------------------------------- URL handling

    def _on_url_changed(self, entry: Gtk.Entry) -> None:
        if self._building:
            return
        text = entry.get_text()
        self._url_text = text
        if self._url_error:
            self._hide_url_error()
        if self._downloading:
            return
        url = self._read_url()
        if self._current_info is not None and url != self._info_url:
            self._current_info = None
            self._info_url = None
            self._thumbnail_texture = None
            self._thumb_generation += 1
            self._set_hero_empty()
            self._reset_qualities()
            self._refresh_controls()
        elif not self._info_loading and self._current_info is None and not text.strip():
            self._set_hero_empty()

    def _read_url(self) -> str:
        if not hasattr(self, "url_entry"):
            return ""
        text = self.url_entry.get_text().strip()
        if (
            text
            and not SCHEME_RE.match(text)
            and " " not in text
            and BARE_HOST_RE.match(text)
        ):
            text = "https://" + text
            self.url_entry.set_text(text)
        return text

    @staticmethod
    def _valid_url(url: str) -> bool:
        return bool(SCHEME_RE.match(url)) and "." in url.split("://", 1)[-1]

    def _on_paste_clicked(self, _button: Gtk.Button) -> None:
        if self._building or self._downloading or self._updating:
            return
        display = Gdk.Display.get_default()
        if display is None:
            return
        clipboard = display.get_clipboard()

        def on_text(_clipboard: Gdk.Clipboard, result: Gio.AsyncResult) -> None:
            try:
                text = clipboard.read_text_finish(result)
            except GLib.Error:
                text = None
            if self._closed:
                return
            if text and text.strip():
                self.url_entry.set_text(text.strip())
                if hasattr(self.url_entry, "set_position"):
                    self.url_entry.set_position(-1)
            else:
                self._toast(tr("toast.clipboard_empty"))

        clipboard.read_text_async(None, on_text)

    # ------------------------------------------------------------- metadata

    def _reset_qualities(self) -> None:
        self._quality_options = backend.build_quality_options({})
        self._quality_id = "best"
        self._populate_qualities(self._quality_options, "best")

    def _quality_label(self, option: backend.QualityOption) -> str:
        if option.kind == "best":
            return tr("quality.best")
        if option.kind == "height" and option.height:
            return f"{option.height}p"
        if option.kind == "audio":
            return tr("quality.audio") if self.has_ffmpeg else tr("quality.audio_original")
        return option.id

    def _populate_qualities(
        self, options: list[backend.QualityOption], selected_id: Optional[str] = None
    ) -> None:
        if not options:
            options = backend.build_quality_options({})
        self._quality_options = list(options)
        labels = [self._quality_label(option) for option in options]
        previous = self._building
        self._building = True
        try:
            self.quality_dropdown.set_model(Gtk.StringList.new(labels))
            wanted = selected_id or self._quality_id or "best"
            index = 0
            for idx, option in enumerate(options):
                if option.id == wanted:
                    index = idx
                    break
            self.quality_dropdown.set_selected(index)
            self._quality_id = options[index].id
        finally:
            self._building = previous

    def _selected_quality(self) -> backend.QualityOption:
        index = self.quality_dropdown.get_selected()
        if 0 <= index < len(self._quality_options):
            return self._quality_options[index]
        return backend.QualityOption("best", "best", "bv*+ba/b")

    def _on_quality_changed(self, dropdown: Gtk.DropDown, _pspec: Any) -> None:
        if self._building:
            return
        index = dropdown.get_selected()
        if 0 <= index < len(self._quality_options):
            self._quality_id = self._quality_options[index].id
            self.settings.set("quality_id", self._quality_id)

    def _on_check_clicked(self, *_args: Any) -> None:
        if self._info_loading or self._downloading or self._updating:
            return
        url = self._read_url()
        if not url:
            self._show_url_error(tr("url.empty_error"))
            return
        if not self._valid_url(url):
            self._show_url_error(tr("url.invalid_error"))
            return
        if not self.ytdlp_path:
            self._show_url_error(tr("download.no_ytdlp"))
            return
        cookie_source = self._selected_cookie_source()
        if cookie_source is None:
            return
        cookies, cookies_file = cookie_source

        self._hide_url_error()
        self._info_loading = True
        self._info_generation += 1
        generation = self._info_generation
        self._info_url = url
        self._current_info = None
        self._thumbnail_texture = None
        self._thumb_generation += 1
        self._download_box_hide()
        self._set_hero_checking()
        self._quality_options = backend.build_quality_options({})
        self._quality_id = "best"
        self._populate_qualities(self._quality_options, "best")
        self._refresh_controls()

        path = self.ytdlp_path

        def worker() -> None:
            try:
                info = backend.fetch_info(url, cookies, path, cookies_file=cookies_file)
            except Exception as exc:  # noqa: BLE001
                GLib.idle_add(
                    self._on_info_error, generation, url, str(exc), getattr(exc, "kind", "general")
                )
            else:
                GLib.idle_add(self._on_info_loaded, generation, url, info)

        threading.Thread(target=worker, daemon=True).start()

    def _on_info_loaded(self, generation: int, url: str, info: dict[str, Any]) -> bool:
        if self._closed or generation != self._info_generation:
            return False
        self._info_loading = False
        self._current_info = info
        self._info_url = url
        self._set_hero_info(info)
        options = backend.build_quality_options(info)
        wanted = str(self.settings.get("quality_id", "best"))
        if not any(option.id == wanted for option in options):
            wanted = "best"
        self._populate_qualities(options, wanted)
        thumb_url = info.get("thumbnail")
        if thumb_url:
            self._load_thumbnail(str(thumb_url))
        self._refresh_controls()
        return False

    def _on_info_error(self, generation: int, url: str, message: str, _kind: str) -> bool:
        if self._closed or generation != self._info_generation:
            return False
        self._info_loading = False
        self._current_info = None
        self._info_url = None
        self._set_hero_empty()
        if _kind == "keyring" or backend.is_keyring_error(message):
            message = tr("error.keyring")
        elif "401" in message and "unauthorized" in message.lower():
            message = tr("error.unauthorized")
        self._show_url_error(tr("error.prefix", message=message))
        self._reset_qualities()
        self._refresh_controls()
        return False

    # -------------------------------------------------------------- folder

    def _on_choose_folder(self, _button: Gtk.Button) -> None:
        if self._downloading or self._updating:
            return
        dialog = Gtk.FileDialog()
        dialog.set_title(tr("folder.dialog_title"))
        current = self.settings.download_dir()
        if os.path.isdir(current):
            try:
                dialog.set_initial_folder(Gio.File.new_for_path(current))
            except Exception:
                pass
        dialog.select_folder(self, None, self._on_folder_chosen)

    def _on_folder_chosen(self, dialog: Gtk.FileDialog, result: Gio.AsyncResult) -> None:
        try:
            folder = dialog.select_folder_finish(result)
        except GLib.Error:
            return
        if folder is None:
            return
        path = folder.get_path()
        if not path:
            return
        self.settings.set("download_dir", path)
        if not self._closed and hasattr(self, "folder_label"):
            self.folder_label.set_label(shorten_path(path))
            self.folder_label.set_tooltip_text(path)

    def _on_cookie_changed(self, dropdown: Gtk.DropDown, _pspec: Any) -> None:
        if self._building:
            return
        index = dropdown.get_selected()
        if 0 <= index < len(self.cookie_values):
            self.settings.set("cookie_browser", self.cookie_values[index])
            self._update_cookies_ui()

    def _update_cookies_ui(self) -> None:
        if not hasattr(self, "cookies_file_box"):
            return
        browser = str(self.settings.get("cookie_browser", "chrome"))
        is_file = browser == "file"
        self.cookies_file_box.set_visible(is_file)
        if is_file:
            path = str(self.settings.get("cookies_file", "") or "").strip()
            self.cookies_file_label.set_label(shorten_path(path) if path else tr("cookies.no_file"))
            self.cookies_file_label.set_tooltip_text(path or None)
            self.cookies_hint_label.set_label(tr("cookies.file_hint"))
        else:
            self.cookies_hint_label.set_label(tr("cookies.hint"))

    def _on_choose_cookies_file(self, _button: Gtk.Button) -> None:
        if self._downloading or self._updating:
            return
        dialog = Gtk.FileDialog()
        dialog.set_title(tr("cookies.file_dialog_title"))
        current = os.path.expanduser(str(self.settings.get("cookies_file", "") or "").strip())
        if current and os.path.exists(current):
            try:
                dialog.set_initial_folder(Gio.File.new_for_path(os.path.dirname(current)))
            except Exception:
                pass
        dialog.open(self, None, self._on_cookies_file_chosen)

    def _on_cookies_file_chosen(self, dialog: Gtk.FileDialog, result: Gio.AsyncResult) -> None:
        try:
            selected = dialog.open_finish(result)
        except GLib.Error:
            return
        path = selected.get_path() if selected is not None else None
        if not path:
            return
        self.settings.set("cookies_file", path)
        if not self._closed and hasattr(self, "cookies_file_box"):
            self._update_cookies_ui()

    def _selected_cookie_source(self) -> Optional[tuple[str, str]]:
        browser = str(self.settings.get("cookie_browser", "chrome"))
        if browser == "file":
            path = os.path.expanduser(str(self.settings.get("cookies_file", "") or "").strip())
            if not path or not os.path.isfile(path):
                self._show_url_error(tr("error.cookies_file"))
                return None
            return browser, path
        return browser, ""

    def _on_open_folder(self, _button: Gtk.Button) -> None:
        target = self._download_out_dir or self.settings.download_dir()
        if self._download_path:
            candidate = os.path.dirname(self._download_path)
            if candidate and os.path.isdir(candidate):
                target = candidate
        if not target or not os.path.isdir(target):
            self._toast(tr("toast.open_folder_error"))
            return
        try:
            Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(target).get_uri(), None)
        except GLib.Error:
            self._toast(tr("toast.open_folder_error"))

    # ------------------------------------------------------------ downloads

    def _download_box_hide(self) -> None:
        if hasattr(self, "download_box"):
            self.download_box.set_visible(False)
            self.open_folder_button.set_visible(False)

    def _show_download_status(
        self,
        text: str,
        css_class: str,
        *,
        detail: str = "",
        hint: str = "",
        progress: Optional[float] = None,
    ) -> None:
        self.download_box.set_visible(True)
        self.download_status_label.set_label(text)
        for cls in ("status-muted", "status-ok", "status-error", "status-warning"):
            self.download_status_label.remove_css_class(cls)
        self.download_status_label.add_css_class(css_class)
        self.download_detail_label.set_label(detail)
        self.download_detail_label.set_visible(bool(detail))
        self.download_hint_label.set_label(hint)
        self.download_hint_label.set_visible(bool(hint))
        if progress is None:
            self.download_progress.set_fraction(0.0)
        else:
            self.download_progress.set_fraction(max(0.0, min(1.0, progress)))

    def _on_download_clicked(self, _button: Gtk.Button) -> None:
        if self._downloading:
            self._cancel_download()
            return
        if self._info_loading or self._updating:
            return
        url = self._read_url()
        if not url:
            self._show_url_error(tr("url.empty_error"))
            return
        if not self._valid_url(url):
            self._show_url_error(tr("url.invalid_error"))
            return
        if not self.ytdlp_path:
            self._show_url_error(tr("download.no_ytdlp"))
            return
        cookie_source = self._selected_cookie_source()
        if cookie_source is None:
            return
        cookies, cookies_file = cookie_source

        self._hide_url_error()
        out_dir = self.settings.download_dir()
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as exc:
            self._show_url_error(tr("toast.folder_error", error=str(exc)))
            return

        quality = self._selected_quality()
        cmd = backend.build_download_command(
            self.ytdlp_path,
            url,
            out_dir,
            quality,
            cookies,
            ffmpeg=self.has_ffmpeg,
            cookies_file=cookies_file,
        )
        self._download_cmd = cmd
        self._download_retry_total = 2
        self._download_retries_left = self._download_retry_total
        self._launch_download(cmd, out_dir)

    def _launch_download(self, cmd: list[str], out_dir: str) -> None:
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                errors="replace",
                bufsize=1,
            )
        except OSError as exc:
            self._downloading = False
            self._download_proc = None
            if backend.is_transient_download_error(str(exc)):
                status = tr("error.network_interrupted")
            else:
                status = tr("download.failed", message=str(exc))
            self._show_download_status(status, "status-error")
            self._refresh_controls()
            return

        self._download_proc = proc
        self._download_out_dir = out_dir
        self._download_path = None
        self._downloading = True
        self._cancel_requested = False
        self._download_box_hide()
        self._show_download_status(
            tr("download.preparing"), "status-muted", progress=0.0
        )
        self._refresh_controls()

        def reader() -> None:
            logs: list[str] = []
            try:
                if proc.stdout is not None:
                    for raw in proc.stdout:
                        kind, payload = backend.parse_output_line(raw)
                        if kind == "progress":
                            GLib.idle_add(self._on_download_progress, payload)
                        elif kind == "file":
                            GLib.idle_add(self._on_download_file, payload)
                        elif payload:
                            logs.append(str(payload))
                            del logs[:-12]
            finally:
                returncode = proc.wait()
                GLib.idle_add(
                    self._on_download_finished, returncode, list(logs), out_dir
                )

        threading.Thread(target=reader, daemon=True).start()

    def _retry_download_cb(self, cmd: list[str], out_dir: str) -> bool:
        self._retry_source_id = None
        if self._closed or not self._downloading or self._cancel_requested:
            return False
        self._hide_url_error()
        self._show_download_status(
            tr("download.preparing"), "status-muted", progress=0.0
        )
        self._launch_download(cmd, out_dir)
        return False

    def _on_download_progress(self, payload: dict[str, Any]) -> bool:
        if self._closed or not self._downloading or self._cancel_requested:
            return False
        percent = payload.get("percent")
        if percent is not None:
            self._show_download_status(
                tr("download.status", percent=f"{percent:.0f}"),
                "status-muted",
                detail=self._progress_detail(payload),
                progress=percent / 100.0,
            )
        else:
            self._show_download_status(
                tr("download.status_unknown"),
                "status-muted",
                detail=self._progress_detail(payload),
            )
            if hasattr(self.download_progress, "pulse"):
                self.download_progress.pulse()
        return False

    @staticmethod
    def _progress_detail(payload: dict[str, Any]) -> str:
        parts: list[str] = []
        speed = str(payload.get("speed") or "").strip()
        eta = str(payload.get("eta") or "").strip()
        if speed and speed not in ("Unknown B/s", "Unknown"):
            parts.append(speed)
        if eta and eta not in ("Unknown", "NA"):
            parts.append(tr("download.eta", eta=eta))
        return " · ".join(parts)

    def _on_download_file(self, path: str) -> bool:
        if self._closed:
            return False
        if not self._downloading:
            return False
        self._download_path = path
        return False

    def _cancel_download(self) -> None:
        if not self._downloading:
            return
        if self._download_proc is None and self._retry_source_id is not None:
            GLib.source_remove(self._retry_source_id)
            self._retry_source_id = None
            self._downloading = False
            self._cancel_requested = False
            self._download_retries_left = 0
            self._download_cmd = None
            self._show_download_status(
                tr("download.cancelled"), "status-muted", progress=0.0
            )
            self.open_folder_button.set_visible(False)
            self._refresh_controls()
            return
        if self._download_proc is None:
            return
        self._cancel_requested = True
        self._show_download_status(tr("download.cancelling"), "status-warning")
        proc = self._download_proc
        try:
            proc.terminate()
        except OSError:
            pass

        def force_kill() -> bool:
            if self._download_proc is proc and proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    pass
            return False

        GLib.timeout_add_seconds(3, force_kill)

    def _on_download_finished(self, returncode: int, logs: list[str], out_dir: str) -> bool:
        if self._closed:
            return False
        cancelled = self._cancel_requested
        self._downloading = False
        self._cancel_requested = False
        self._download_proc = None

        if cancelled:
            self._download_retries_left = 0
            self._download_cmd = None
            self._show_download_status(
                tr("download.cancelled"), "status-muted", progress=0.0
            )
            self.open_folder_button.set_visible(False)
        elif returncode == 0:
            self._download_retries_left = 0
            self._download_cmd = None
            path = self._download_path or ""
            name = os.path.basename(path) if path else ""
            text = tr("download.done", name=name) if name else tr("toast.done_title")
            self._show_download_status(text, "status-ok", progress=1.0)
            self.open_folder_button.set_visible(True)
            self._toast(tr("toast.done_title"))
            info = self._current_info or {}
            title = str(info.get("title") or name or "Video")
            site = str(info.get("extractor_key") or info.get("extractor") or "")
            history_path = path or out_dir
            self.history_store.add(title, history_path, site)
            self._refresh_history()
        else:
            all_output = "\n".join(logs)
            message = ""
            for line in reversed(logs):
                if line.upper().startswith("ERROR:"):
                    message = line.split(":", 1)[1].strip() or line
                    break
            if not message and logs:
                message = logs[-1]
            if not message:
                message = tr("download.unknown_error")
            if len(message) > 240:
                message = message[:237] + "…"
            if backend.is_keyring_error(all_output):
                self._download_retries_left = 0
                status_text = tr("error.keyring")
                hint = tr("download.error_hint")
            elif "401" in message.lower() and "unauthorized" in message.lower():
                self._download_retries_left = 0
                status_text = tr("error.unauthorized")
                hint = tr("download.error_hint")
            elif backend.is_transient_download_error(all_output):
                if self._download_retries_left > 0 and self._download_cmd:
                    attempt = self._download_retry_total - self._download_retries_left + 1
                    self._download_retries_left -= 1
                    self._downloading = True
                    self._cancel_requested = False
                    self._show_download_status(
                        tr(
                            "download.retrying",
                            attempt=attempt,
                            total=self._download_retry_total,
                        ),
                        "status-warning",
                    )
                    self._refresh_controls()
                    self._retry_source_id = GLib.timeout_add_seconds(
                        2,
                        self._retry_download_cb,
                        self._download_cmd,
                        out_dir,
                    )
                    return False
                self._download_retries_left = 0
                self._download_cmd = None
                status_text = tr("error.network_interrupted")
                hint = ""
            else:
                self._download_retries_left = 0
                self._download_cmd = None
                status_text = tr("download.failed", message=message)
                hint = tr("download.error_hint")
            self._show_download_status(
                status_text,
                "status-error",
                hint=hint,
            )
            self.open_folder_button.set_visible(False)
        self._refresh_controls()
        return False

    # -------------------------------------------------------------- history

    def _refresh_history(self) -> None:
        if not hasattr(self, "history_list"):
            return
        child = self.history_list.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.history_list.remove(child)
            child = next_child

        items = self.history_store.recent()
        if not items:
            empty = Gtk.Label(label=tr("history.empty"))
            empty.add_css_class("status-muted")
            empty.set_xalign(0)
            empty.set_wrap(True)
            self.history_list.append(empty)
            return

        for item in items:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row.add_css_class("history-row")

            bubble = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            bubble.add_css_class("icon-bubble")
            bubble.set_valign(Gtk.Align.CENTER)
            icon = Gtk.Image.new_from_icon_name("object-select-symbolic")
            icon.set_pixel_size(16)
            bubble.append(icon)
            row.append(bubble)

            texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            texts.set_hexpand(True)
            title = Gtk.Label(label=str(item.get("title") or "Video"))
            title.add_css_class("history-title")
            title.set_xalign(0)
            title.set_ellipsize(Pango.EllipsizeMode.END)
            texts.append(title)
            subtitle_text = os.path.basename(str(item.get("path") or ""))
            site = str(item.get("site") or "")
            if site:
                subtitle_text = f"{site.upper()} · {subtitle_text}" if subtitle_text else site.upper()
            subtitle = Gtk.Label(label=subtitle_text or "—")
            subtitle.add_css_class("history-sub")
            subtitle.set_xalign(0)
            subtitle.set_ellipsize(Pango.EllipsizeMode.END)
            texts.append(subtitle)
            row.append(texts)

            when = Gtk.Label(label=format_time(item.get("time")))
            when.add_css_class("history-time")
            when.set_valign(Gtk.Align.CENTER)
            row.append(when)
            self.history_list.append(row)

    # -------------------------------------------------------------- yt-dlp

    def _refresh_ytdlp_ui(self) -> None:
        if not hasattr(self, "installed_value_label"):
            return
        if self.ytdlp_version:
            self.installed_value_label.set_label(self.ytdlp_version)
        else:
            self.installed_value_label.set_label(tr("ytdlp.version.none"))

        if self._checking_update:
            latest_text = tr("ytdlp.version.checking")
        elif self.latest_version:
            latest_text = self.latest_version
        else:
            latest_text = "—"
        self.latest_value_label.set_label(latest_text)

        # Status line
        status_kind = "muted"
        status_text = ""
        if self._updating:
            status_kind = "muted"
            status_text = self._update_progress_text or tr("ytdlp.update.updating")
        elif self._checking_update:
            status_text = tr("ytdlp.update.checking")
        elif not self.ytdlp_version:
            status_kind = "warning"
            status_text = tr("ytdlp.version.none")
        elif self.latest_version and backend.is_newer(self.latest_version, self.ytdlp_version):
            status_kind = "warning"
            status_text = tr("ytdlp.update.available", version=self.latest_version)
        elif self.latest_version and self.ytdlp_version:
            status_kind = "ok"
            status_text = tr("ytdlp.update.up_to_date")
        elif self._update_message:
            status_kind, status_text = self._update_message
        if self._update_message and not self._updating and status_kind == "muted":
            status_kind, status_text = self._update_message

        self.update_status_label.set_label(status_text)
        self.update_status_label.set_visible(bool(status_text))
        for cls in ("status-muted", "status-ok", "status-error", "status-warning"):
            self.update_status_label.remove_css_class(cls)
        self.update_status_label.add_css_class(f"status-{status_kind}")

        # Progress bar
        self.update_progress.set_visible(self._updating)
        if self._updating:
            self.update_progress.set_fraction(max(0.0, min(1.0, self._update_progress)))

        # Buttons
        self.check_update_button.set_label(
            tr("ytdlp.update.checking") if self._checking_update else tr("ytdlp.update.check")
        )
        needs_update = bool(self.latest_version) and (
            not self.ytdlp_version or backend.is_newer(self.latest_version, self.ytdlp_version)
        )
        show_action = self._updating or needs_update or not self.ytdlp_path
        self.update_action_button.set_visible(show_action)
        if self._updating:
            self.update_action_button.set_label(tr("ytdlp.update.updating"))
        elif not self.ytdlp_path:
            self.update_action_button.set_label(tr("ytdlp.update.install"))
        else:
            self.update_action_button.set_label(tr("ytdlp.update.update"))

    def _on_check_update_clicked(self, _button: Gtk.Button) -> None:
        self._check_updates(auto=False)

    def _check_updates(self, *, auto: bool) -> None:
        if self._checking_update or self._updating:
            return
        self._checking_update = True
        if not auto:
            self._update_message = None
        self._refresh_ytdlp_ui()
        self._refresh_controls()

        def worker() -> None:
            try:
                latest = backend.get_latest_version()
            except Exception as exc:  # noqa: BLE001
                GLib.idle_add(self._on_update_check_error, str(exc), getattr(exc, "kind", "network"), auto)
            else:
                GLib.idle_add(self._on_update_check_done, latest)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_check_done(self, latest: str) -> bool:
        if self._closed:
            return False
        self._checking_update = False
        self.latest_version = latest
        self._refresh_ytdlp_ui()
        self._refresh_controls()
        return False

    def _on_update_check_error(self, message: str, kind: str, auto: bool) -> bool:
        if self._closed:
            return False
        self._checking_update = False
        if not auto:
            text = tr("ytdlp.update.network_error") if kind == "network" else message
            self._update_message = ("error", text)
            self._toast(text)
        self._refresh_ytdlp_ui()
        self._refresh_controls()
        return False

    def _on_update_action_clicked(self, _button: Gtk.Button) -> None:
        self._start_update()

    def _start_update(self) -> None:
        if self._updating or self._downloading or self._info_loading or self._checking_update:
            return
        self._updating = True
        self._update_message = None
        self._update_progress = 0.0
        self._update_progress_text = tr("ytdlp.update.updating")
        self._refresh_ytdlp_ui()
        self._refresh_controls()

        def progress(downloaded: int, total: int) -> None:
            GLib.idle_add(self._on_update_progress, downloaded, total)

        def stage(name: str) -> None:
            GLib.idle_add(self._on_update_stage, name)

        def worker() -> None:
            try:
                version, _path = backend.update_ytdlp(progress, stage)
            except Exception as exc:  # noqa: BLE001
                GLib.idle_add(
                    self._on_update_finished, None, str(exc), getattr(exc, "kind", "general")
                )
            else:
                GLib.idle_add(self._on_update_finished, version, None, None)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_progress(self, downloaded: int, total: int) -> bool:
        if self._closed or not self._updating:
            return False
        if total > 0:
            self._update_progress = downloaded / total
            percent = f"{self._update_progress * 100:.0f}"
            detail = tr(
                "ytdlp.update.progress_bytes",
                downloaded=backend.human_size(downloaded),
                total=backend.human_size(total),
            )
            self._update_progress_text = (
                f"{tr('ytdlp.update.progress', percent=percent)} · {detail}"
            )
        else:
            self._update_progress_text = tr("ytdlp.update.updating")
        self._refresh_ytdlp_ui()
        return False

    def _on_update_stage(self, name: str) -> bool:
        if self._closed or not self._updating:
            return False
        if name == "verifying":
            self._update_progress = 1.0
            self._update_progress_text = tr("ytdlp.update.verifying")
            self._refresh_ytdlp_ui()
        return False

    def _on_update_finished(
        self, version: Optional[str], message: Optional[str], kind: Optional[str]
    ) -> bool:
        if self._closed:
            return False
        self._updating = False
        self._update_progress = 0.0
        self._update_progress_text = ""
        if message:
            if kind == "network":
                text = tr("ytdlp.update.network_error")
            elif kind == "checksum":
                text = tr("ytdlp.update.checksum_error")
            else:
                text = tr("ytdlp.update.failed", message=message)
            self._update_message = ("error", text)
            self._toast(text)
        elif version:
            self.ytdlp_path = backend.find_ytdlp()
            self.ytdlp_version = backend.ytdlp_version(self.ytdlp_path)
            self.latest_version = version
            self._update_message = None
            self._toast(tr("ytdlp.update.done", version=version))
        self._refresh_ytdlp_ui()
        self._refresh_controls()
        return False

    # ---------------------------------------------------------- sensitivity

    def _refresh_controls(self) -> None:
        if not hasattr(self, "url_entry"):
            return
        downloading = self._downloading
        loading = self._info_loading
        updating = self._updating
        checking = self._checking_update

        can_edit = not (downloading or loading or updating)
        self.url_entry.set_sensitive(can_edit)
        self.paste_button.set_sensitive(can_edit)
        self.check_button.set_sensitive(can_edit and not checking)
        self.check_button.set_label(tr("url.checking") if loading else tr("url.check"))

        self.quality_dropdown.set_sensitive(can_edit)
        self.choose_folder_button.set_sensitive(not (downloading or updating))
        self.cookie_dropdown.set_sensitive(not (downloading or updating))
        if hasattr(self, "choose_cookies_button"):
            self.choose_cookies_button.set_sensitive(not (downloading or updating))

        self.download_button.set_label(
            tr("download.cancel") if downloading else tr("download.button")
        )
        if downloading:
            self.download_button.set_sensitive(True)
        else:
            self.download_button.set_sensitive(
                bool(self.ytdlp_path) and not (loading or updating or checking)
            )
        if hasattr(self, "lang_dropdown"):
            self.lang_dropdown.set_sensitive(not (downloading or loading or updating))

        if hasattr(self, "check_update_button"):
            self.check_update_button.set_sensitive(
                not (checking or updating or downloading)
            )
            self.update_action_button.set_sensitive(
                not (updating or downloading or checking)
            )

    # ------------------------------------------------------------- language

    def _on_language_changed(self, dropdown: Gtk.DropDown, _pspec: Any) -> None:
        if self._building:
            return
        index = dropdown.get_selected()
        if not (0 <= index < len(i18n.LANGUAGE_CHOICES)):
            return
        choice = i18n.LANGUAGE_CHOICES[index]
        if choice == self.settings.get("language"):
            return
        self.settings.set("language", choice)
        i18n.set_language(i18n.resolve_language(choice))
        if self._downloading or self._info_loading or self._updating:
            return
        self._rebuild_ui()

    def _on_open_sites_clicked(self, _button: Gtk.Button) -> None:
        if self.sites_window is not None:
            self.sites_window.present()
            return
        self.sites_window = SupportedSitesWindow(self, self.ytdlp_path)
        self.sites_window.connect("close-request", self._on_sites_closed)
        self.sites_window.present()

    def _on_sites_closed(self, *_args: Any) -> bool:
        self.sites_window = None
        return False

    def _close_sites_window(self) -> None:
        if self.sites_window is not None:
            window = self.sites_window
            self.sites_window = None
            try:
                window.close()
            except Exception:
                pass

    def _rebuild_ui(self) -> None:
        self._close_sites_window()
        saved_error = self._url_error
        # Let a focused text widget emit focus-out before it is replaced.
        self.set_focus(None)
        self._build_ui()
        self._url_error = saved_error
        if saved_error:
            self._show_url_error(saved_error)
        else:
            self._hide_url_error()

    # ----------------------------------------------------------- lifecycle

    def _on_close_request(self, *_args: Any) -> bool:
        self._closed = True
        self._close_sites_window()
        if self._retry_source_id is not None:
            try:
                GLib.source_remove(self._retry_source_id)
            except Exception:
                pass
            self._retry_source_id = None
        proc = self._download_proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass
        return False
