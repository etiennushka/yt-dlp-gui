"""Application paths, persistent settings and download history."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

APP_SLUG = "yt-dlp-gui"
MAX_HISTORY = 20
HISTORY_VISIBLE = 5

COOKIE_BROWSERS = [
    "chrome",
    "chromium",
    "firefox",
    "brave",
    "edge",
    "opera",
    "vivaldi",
]

DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "system",  # system | en | ru | zh
    "download_dir": "",  # empty -> XDG download directory
    "cookie_browser": "chrome",  # COOKIE_BROWSERS, "none" or "file"
    "cookies_file": "",  # path to Netscape cookies.txt when cookie_browser == "file"
    "quality_id": "best",
}


def _xdg_dir(env_var: str, fallback: str) -> Path:
    value = os.environ.get(env_var)
    base = Path(value) if value else Path.home() / fallback
    return base / APP_SLUG


def data_dir() -> Path:
    """Directory for the managed yt-dlp binary and other app data."""
    path = _xdg_dir("XDG_DATA_HOME", ".local/share")
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_dir() -> Path:
    """Directory for settings and history."""
    path = _xdg_dir("XDG_CONFIG_HOME", ".config")
    path.mkdir(parents=True, exist_ok=True)
    return path


def local_ytdlp_path() -> Path:
    return data_dir() / "bin" / "yt-dlp"


def default_download_dir() -> str:
    """Best guess for the user's download folder."""
    try:
        from gi.repository import GLib

        directory = GLib.get_user_special_dir(
            GLib.UserDirectory.DIRECTORY_DOWNLOAD
        )
        if directory:
            return directory
    except Exception:
        pass
    return str(Path.home() / "Downloads")


def atomic_write_json(path: Path, data: Any) -> None:
    """Write JSON atomically so a crash cannot corrupt the file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class Settings:
    """Tiny JSON-backed settings store."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else config_dir() / "settings.json"
        self.data: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                stored = json.load(handle)
            if isinstance(stored, dict):
                for key in DEFAULT_SETTINGS:
                    if key in stored:
                        self.data[key] = stored[key]
        except (OSError, ValueError):
            pass
        if self.data.get("cookie_browser") not in COOKIE_BROWSERS + ["none", "file"]:
            self.data["cookie_browser"] = DEFAULT_SETTINGS["cookie_browser"]
        if self.data.get("language") not in ("system", "en", "ru", "zh"):
            self.data["language"] = "system"

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        if self.data.get(key) != value:
            self.data[key] = value
            self.save()

    def save(self) -> None:
        atomic_write_json(self.path, self.data)

    def download_dir(self) -> str:
        value = str(self.data.get("download_dir") or "").strip()
        if not value:
            return default_download_dir()
        return os.path.expanduser(value)


class History:
    """Last downloads, persisted between sessions."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else config_dir() / "history.json"
        self.items: list[dict[str, Any]] = []
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                stored = json.load(handle)
            if isinstance(stored, list):
                self.items = [item for item in stored if isinstance(item, dict)]
        except (OSError, ValueError):
            self.items = []
        self.items = self.items[:MAX_HISTORY]

    def add(self, title: str, path: str, site: str = "") -> None:
        self.items.insert(
            0,
            {
                "title": title or os.path.basename(path) or "video",
                "path": path,
                "site": site,
                "time": int(time.time()),
            },
        )
        self.items = self.items[:MAX_HISTORY]
        try:
            atomic_write_json(self.path, self.items)
        except OSError:
            pass

    def recent(self) -> list[dict[str, Any]]:
        return self.items[:HISTORY_VISIBLE]
