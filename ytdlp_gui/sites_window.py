"""A separate reference window: what can be downloaded and what cannot."""

from __future__ import annotations

import threading
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk, Pango  # noqa: E402

from . import APP_ID, backend  # noqa: E402
from .i18n import tr  # noqa: E402

SUPPORTED_SITES_URL = "https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md"

# Brand names are intentionally not translated; generic labels use i18n keys.
CATEGORY_VIDEO = [
    "YouTube",
    "TikTok",
    "Twitter / X",
    "Facebook",
    "Reddit",
    "Vimeo",
    "Twitch",
    "Dailymotion",
    "Rumble",
    "PeerTube",
    "Bilibili",
    "Weibo",
    "Douyin",
]
CATEGORY_RU = ["VK Video", "Rutube"]
CATEGORY_INSTAGRAM = [(None, "sites.chip.reels_posts")]
CATEGORY_AUDIO = [
    "SoundCloud",
    "Bandcamp",
    "Mixcloud",
    "Archive.org",
    (None, "sites.chip.podcasts"),
]
CATEGORY_DIRECT = [
    "MP4 / WebM",
    "M3U8 / HLS",
    "MP3",
    (None, "sites.chip.news"),
]

NEEDS = [
    ("dialog-password-symbolic", "sites.need.cookies.title", "sites.need.cookies.desc"),
    ("applications-multimedia-symbolic", "sites.need.ffmpeg.title", "sites.need.ffmpeg.desc"),
    ("utilities-terminal-symbolic", "sites.need.deno.title", "sites.need.deno.desc"),
]

CANNOT = [
    ("sites.cannot.drm.title", "sites.cannot.drm.desc"),
    ("sites.cannot.threads.title", "sites.cannot.threads.desc"),
    ("sites.cannot.playlist.title", "sites.cannot.playlist.desc"),
    ("sites.cannot.private.title", "sites.cannot.private.desc"),
]


def _chip_text(item: object) -> str:
    """An item is either a plain brand name or (None, translation_key)."""
    if isinstance(item, tuple) and len(item) == 2 and item[1]:
        return tr(str(item[1]))
    return str(item)


def _build_category_card(
    title_key: str, desc_key: str, chips: list[object]
) -> Gtk.Widget:
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.add_css_class("category-card")
    card.set_hexpand(True)

    title = Gtk.Label(label=tr(title_key))
    title.add_css_class("card-title")
    title.set_xalign(0)
    card.append(title)

    desc = Gtk.Label(label=tr(desc_key))
    desc.add_css_class("card-sub")
    desc.set_xalign(0)
    desc.set_wrap(True)
    desc.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    card.append(desc)

    flow = Gtk.FlowBox()
    flow.add_css_class("chip-flow")
    flow.set_selection_mode(Gtk.SelectionMode.NONE)
    flow.set_homogeneous(False)
    flow.set_column_spacing(6)
    flow.set_row_spacing(6)
    flow.set_max_children_per_line(4)
    flow.set_valign(Gtk.Align.START)
    for item in chips:
        chip = Gtk.Box()
        chip.add_css_class("chip")
        label = Gtk.Label(label=_chip_text(item))
        chip.append(label)
        child = Gtk.FlowBoxChild()
        child.add_css_class("chip-cell")
        child.set_child(chip)
        flow.append(child)
    card.append(flow)
    return card


def _build_info_row(icon_name: str, title: str, desc: str) -> Gtk.Widget:
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    row.add_css_class("info-row")

    bubble = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    bubble.add_css_class("icon-bubble")
    bubble.set_valign(Gtk.Align.START)
    icon = Gtk.Image.new_from_icon_name(icon_name)
    icon.set_pixel_size(18)
    icon.set_halign(Gtk.Align.CENTER)
    icon.set_valign(Gtk.Align.CENTER)
    bubble.append(icon)
    row.append(bubble)

    texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    texts.set_hexpand(True)
    title_label = Gtk.Label(label=title)
    title_label.add_css_class("info-title")
    title_label.set_xalign(0)
    texts.append(title_label)
    desc_label = Gtk.Label(label=desc)
    desc_label.add_css_class("status-muted")
    desc_label.set_xalign(0)
    desc_label.set_wrap(True)
    desc_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    texts.append(desc_label)
    row.append(texts)
    return row


class SupportedSitesWindow(Adw.Window):
    """Reference window opened from the main window's Supported sites card."""

    def __init__(self, parent: Gtk.Window, ytdlp_path: Optional[str]) -> None:
        super().__init__()
        self._closed = False
        self.set_title(tr("sites.title"))
        self.set_default_size(920, 860)
        self.set_size_request(720, 600)
        self.set_transient_for(parent)
        self.set_modal(True)

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(self._build_headerbar())

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.add_css_class("pad-0")

        clamp = Adw.Clamp()
        clamp.set_maximum_size(1000)
        clamp.set_tightening_threshold(820)
        clamp.set_child(self._build_page())
        scroller.set_child(clamp)
        toolbar.set_content(scroller)
        self.set_content(toolbar)

        self.connect("close-request", self._on_close_request)
        self._load_extractor_count(ytdlp_path)

    # ------------------------------------------------------------------ UI

    def _build_headerbar(self) -> Adw.HeaderBar:
        header = Adw.HeaderBar()
        header.add_css_class("app-headerbar")

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        title_box.set_valign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name(APP_ID)
        icon.set_pixel_size(24)
        title_box.append(icon)
        title = Gtk.Label(label=tr("sites.title"))
        title.add_css_class("header-title")
        title_box.append(title)
        header.set_title_widget(title_box)
        return header

    def _build_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        page.add_css_class("page")

        # Dark summary card
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        hero.add_css_class("hero-card")
        badge = Gtk.Label(label="yt-dlp")
        badge.add_css_class("tag")
        badge.set_halign(Gtk.Align.START)
        hero.append(badge)
        self.count_label = Gtk.Label(label=tr("sites.hero.title_unknown"))
        self.count_label.add_css_class("hero-title")
        self.count_label.set_xalign(0)
        self.count_label.set_wrap(True)
        self.count_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        hero.append(self.count_label)
        hero_sub = Gtk.Label(label=tr("sites.hero.subtitle"))
        hero_sub.add_css_class("hero-subtitle")
        hero_sub.set_xalign(0)
        hero_sub.set_wrap(True)
        hero_sub.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        hero.append(hero_sub)
        page.append(hero)

        # Where you can download from
        page.append(self._section_label("sites.section.can"))
        grid = Gtk.Grid(column_spacing=14, row_spacing=14, column_homogeneous=True)
        grid.set_hexpand(True)
        grid.attach(
            _build_category_card(
                "sites.cat.video.title", "sites.cat.video.desc", CATEGORY_VIDEO
            ),
            0,
            0,
            1,
            1,
        )
        grid.attach(
            _build_category_card("sites.cat.ru.title", "sites.cat.ru.desc", CATEGORY_RU),
            1,
            0,
            1,
            1,
        )
        grid.attach(
            _build_category_card(
                "sites.cat.instagram.title", "sites.cat.instagram.desc", CATEGORY_INSTAGRAM
            ),
            0,
            1,
            1,
            1,
        )
        grid.attach(
            _build_category_card(
                "sites.cat.audio.title", "sites.cat.audio.desc", CATEGORY_AUDIO
            ),
            1,
            1,
            1,
            1,
        )
        grid.attach(
            _build_category_card(
                "sites.cat.direct.title", "sites.cat.direct.desc", CATEGORY_DIRECT
            ),
            0,
            2,
            2,
            1,
        )
        page.append(grid)

        # What some sites need
        page.append(self._section_label("sites.section.need"))
        needs_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        needs_card.add_css_class("card")
        for icon_name, title_key, desc_key in NEEDS:
            needs_card.append(
                _build_info_row(icon_name, tr(title_key), tr(desc_key))
            )
        page.append(needs_card)

        # What is not supported
        page.append(self._section_label("sites.section.cannot"))
        cannot_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        cannot_card.add_css_class("card")
        for title_key, desc_key in CANNOT:
            cannot_card.append(
                _build_info_row(
                    "window-close-symbolic", tr(title_key), tr(desc_key)
                )
            )
        page.append(cannot_card)

        # Full list link
        link_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        link_card.add_css_class("card")
        link_card.add_css_class("card-tight")
        link_bubble = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        link_bubble.add_css_class("icon-bubble")
        link_bubble.set_valign(Gtk.Align.CENTER)
        link_icon = Gtk.Image.new_from_icon_name("web-browser-symbolic")
        link_icon.set_pixel_size(18)
        link_bubble.append(link_icon)
        link_card.append(link_bubble)
        self.link_hint_label = Gtk.Label(label=tr("sites.link.hint"))
        self.link_hint_label.add_css_class("status-muted")
        self.link_hint_label.set_xalign(0)
        self.link_hint_label.set_wrap(True)
        self.link_hint_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.link_hint_label.set_hexpand(True)
        link_card.append(self.link_hint_label)
        self.link_button = Gtk.Button.new_with_label(tr("sites.link.button"))
        self.link_button.add_css_class("btn-dark")
        self.link_button.set_valign(Gtk.Align.CENTER)
        self.link_button.connect("clicked", self._on_open_full_list)
        link_card.append(self.link_button)
        page.append(link_card)

        return page

    @staticmethod
    def _section_label(key: str) -> Gtk.Label:
        label = Gtk.Label(label=tr(key))
        label.add_css_class("caption")
        label.set_xalign(0)
        return label

    # ------------------------------------------------------------- actions

    def _on_open_full_list(self, _button: Gtk.Button) -> None:
        try:
            Gio.AppInfo.launch_default_for_uri(SUPPORTED_SITES_URL, None)
        except GLib.Error:
            self.link_hint_label.set_label(tr("sites.link.error"))
            self.link_hint_label.remove_css_class("status-muted")
            self.link_hint_label.add_css_class("status-error")

    def _load_extractor_count(self, ytdlp_path: Optional[str]) -> None:
        if not ytdlp_path:
            return

        def worker() -> None:
            count = backend.count_extractors(ytdlp_path)
            if count:
                GLib.idle_add(self._on_count_loaded, count)

        threading.Thread(target=worker, daemon=True).start()

    def _on_count_loaded(self, count: int) -> bool:
        if self._closed:
            return False
        self.count_label.set_label(tr("sites.hero.title", count=count))
        return False

    def _on_close_request(self, *_args: object) -> bool:
        self._closed = True
        return False
