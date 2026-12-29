"""All yt-dlp interactions: locating, updating, metadata, downloads."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from . import __version__
from . import config

RELEASES_LATEST = "https://github.com/yt-dlp/yt-dlp/releases/latest"
RELEASES_BASE = "https://github.com/yt-dlp/yt-dlp/releases/download"
USER_AGENT = f"yt-dlp-gui/{__version__}"

PROGRESS_PREFIX = "PROGRESS:"
FILE_PREFIX = "FILE:"
# The first "download:" is yt-dlp's progress type selector; "PROGRESS:" is a
# literal marker that lets us tell progress lines apart from ordinary output.
PROGRESS_TEMPLATE = (
    "download:PROGRESS:%(progress.downloaded_bytes)s|%(progress.total_bytes)s|"
    "%(progress.total_bytes_estimate)s|%(progress._speed_str)s|"
    "%(progress._eta_str)s"
)
# Keep every download directly in the user-selected folder: no per-channel
# or per-uploader subfolders are created.
OUTPUT_TEMPLATE = "%(title).80s [%(id)s].%(ext)s"

ProgressCallback = Callable[[int, int], None]
StageCallback = Callable[[str], None]


class YtDlpError(RuntimeError):
    """Error raised by the backend; ``kind`` lets the UI show a better hint."""

    def __init__(self, message: str, *, kind: str = "general") -> None:
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class QualityOption:
    """One entry in the quality dropdown."""

    id: str
    kind: str  # "best" | "height" | "audio"
    selector: str
    height: Optional[int] = None


# ---------------------------------------------------------------------------
# Locating the binary
# ---------------------------------------------------------------------------


def find_ytdlp() -> Optional[str]:
    """Prefer the self-updated copy, then a system-installed yt-dlp."""
    local = config.local_ytdlp_path()
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return shutil.which("yt-dlp")


def ytdlp_version(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    try:
        result = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return lines[0] if lines else None


def asset_name() -> str:
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        return "yt-dlp_linux"
    if machine in ("aarch64", "arm64"):
        return "yt-dlp_linux_aarch64"
    return "yt-dlp"


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def count_extractors(ytdlp_path: Optional[str] = None, timeout: int = 20) -> Optional[int]:
    """Return how many extractors the installed yt-dlp reports."""
    binary = ytdlp_path or find_ytdlp()
    if not binary:
        return None
    try:
        result = subprocess.run(
            [binary, "--list-extractors"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return sum(1 for line in result.stdout.splitlines() if line.strip())


# ---------------------------------------------------------------------------
# Version checks and self-update
# ---------------------------------------------------------------------------


def _version_key(version: Optional[str]) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version or ""))


def is_newer(latest: Optional[str], current: Optional[str]) -> bool:
    if not latest:
        return False
    if not current:
        return True
    return _version_key(latest) > _version_key(current)


def _request(url: str, method: str = "GET") -> urllib.request.Request:
    return urllib.request.Request(
        url,
        method=method,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/octet-stream, */*;q=0.5",
        },
    )


def get_latest_version() -> str:
    """Find the latest release tag via the GitHub redirect (no API rate limits)."""
    final_url = ""
    try:
        with urllib.request.urlopen(_request(RELEASES_LATEST, "HEAD"), timeout=20) as resp:
            final_url = resp.geturl()
    except Exception:
        try:
            with urllib.request.urlopen(_request(RELEASES_LATEST), timeout=20) as resp:
                final_url = resp.geturl()
        except Exception as exc:  # noqa: BLE001 - network errors vary
            raise YtDlpError(str(exc), kind="network") from exc
    match = re.search(r"/tag/([^/?#]+)", final_url)
    if not match:
        raise YtDlpError("No release tag found", kind="network")
    return match.group(1)


def _download_checksums(version: str) -> dict[str, str]:
    url = f"{RELEASES_BASE}/{version}/SHA2-256SUMS"
    try:
        with urllib.request.urlopen(_request(url), timeout=30) as resp:
            text = resp.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        raise YtDlpError(str(exc), kind="network") from exc
    sums: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            sums[parts[1].lstrip("*")] = parts[0].lower()
    return sums


def update_ytdlp(
    progress_cb: Optional[ProgressCallback] = None,
    stage_cb: Optional[StageCallback] = None,
    dest: Optional[Path] = None,
) -> tuple[str, Path]:
    """Download the latest standalone yt-dlp binary and verify its checksum.

    Returns ``(version, path)``. Never leaves a partial binary behind: the new
    file is written next to the destination and atomically moved into place.
    """
    version = get_latest_version()
    asset = asset_name()
    target = Path(dest) if dest else config.local_ytdlp_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    checksums = _download_checksums(version)
    expected = checksums.get(asset)
    if not expected:
        raise YtDlpError(f"No checksum for {asset}", kind="checksum")

    url = f"{RELEASES_BASE}/{version}/{asset}"
    fd, tmp_name = tempfile.mkstemp(
        prefix=".yt-dlp.", suffix=".download", dir=str(target.parent)
    )
    hasher = hashlib.sha256()
    downloaded = 0
    try:
        try:
            with os.fdopen(fd, "wb") as handle:
                with urllib.request.urlopen(_request(url), timeout=60) as resp:
                    header = resp.headers.get("Content-Length")
                    total = int(header) if header and header.isdigit() else 0
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        hasher.update(chunk)
                        downloaded += len(chunk)
                        if progress_cb:
                            progress_cb(downloaded, total)
        except YtDlpError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise YtDlpError(str(exc), kind="network") from exc

        if stage_cb:
            stage_cb("verifying")
        if hasher.hexdigest().lower() != expected:
            raise YtDlpError("Checksum mismatch", kind="checksum")

        os.chmod(tmp_name, 0o755)
        os.replace(tmp_name, target)
        tmp_name = ""
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    return version, target


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------


def _cookie_args(browser: Optional[str], cookies_file: Optional[str] = None) -> list[str]:
    if browser == "file":
        path = os.path.expanduser(str(cookies_file or "").strip())
        if path and os.path.isfile(path):
            return ["--cookies", path]
        return []
    if browser and browser != "none":
        return ["--cookies-from-browser", browser]
    return []


KEYRING_MARKERS = (
    "failed to read from keyring",
    "failed to decrypt cookie",
    "could not read from keyring",
)


def _clean_error(stderr: str, stdout: str = "") -> str:
    text = (stderr or "").strip() or (stdout or "").strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # A keyring failure is often followed by a secondary site error such as
    # "HTTP Error 401: Unauthorized". Keep the real cause visible.
    lowered = text.lower()
    if any(marker in lowered for marker in KEYRING_MARKERS):
        for line in lines:
            if any(marker in line.lower() for marker in KEYRING_MARKERS):
                if line.upper().startswith("ERROR:"):
                    return line.split(":", 1)[1].strip() or line
                return line
        return "failed to read from keyring"
    for line in reversed(lines):
        if line.upper().startswith("ERROR:"):
            return line.split(":", 1)[1].strip() or line
    return lines[-1] if lines else "Unknown error"


def is_keyring_error(message: str) -> bool:
    """True when yt-dlp could not read browser cookies from the OS keyring."""
    text = (message or "").lower()
    return any(marker in text for marker in KEYRING_MARKERS)


TRANSIENT_DOWNLOAD_MARKERS = (
    "remote peer disconnected",
    "connection reset",
    "connection aborted",
    "connection refused",
    "timed out",
    "temporarily unavailable",
    "network is unreachable",
    "unexpected eof",
    "incomplete read",
    "remote end closed connection",
    "server closed the connection",
)


def is_transient_download_error(message: str) -> bool:
    """True for network hiccups where retrying the download makes sense."""
    text = (message or "").lower()
    if is_keyring_error(text) or ("401" in text and "unauthorized" in text):
        return False
    return any(marker in text for marker in TRANSIENT_DOWNLOAD_MARKERS)


def try_unlock_keyring(cookie_browser: Optional[str] = "chrome", timeout: int = 20) -> bool:
    """Nudge GNOME Keyring to unlock the login collection.

    After gnome-keyring-daemon crashes and is restarted by systemd, the
    replacement daemon can start with the login collection locked. Looking up
    a secret through libsecret (secret-tool) asks the keyring to unlock; on an
    unlocked or passwordless collection it returns immediately, otherwise the
    user gets the usual unlock prompt.
    """
    tool = shutil.which("secret-tool")
    if not tool:
        return False
    browser = (cookie_browser or "chrome").lower()
    if browser in ("chromium", "brave", "edge", "opera", "vivaldi"):
        # Chromium-based browsers store their key as application=chrome on
        # Linux as well; fall back to the browser name if that fails.
        candidates = ["chrome", browser]
    else:
        candidates = ["chrome"]
    for name in candidates:
        try:
            result = subprocess.run(
                [tool, "lookup", "application", name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        if result.returncode == 0:
            return True
    return False


def fetch_info(
    url: str,
    cookie_browser: Optional[str] = "chrome",
    ytdlp_path: Optional[str] = None,
    timeout: int = 120,
    retries: int = 3,
    retry_delay: float = 1.2,
    cookies_file: Optional[str] = None,
) -> dict[str, Any]:
    """Ask yt-dlp for JSON metadata of a single item.

    A freshly restarted GNOME Keyring or a temporarily locked keyring can make
    the first attempt fail with "failed to read from keyring" (sometimes
    followed by a misleading site error). Such failures are retried a few
    times; before retrying we ask the keyring to unlock.
    """
    binary = ytdlp_path or find_ytdlp()
    if not binary:
        raise YtDlpError("yt-dlp is not installed", kind="no_ytdlp")
    cmd = [
        binary,
        "--dump-single-json",
        "--skip-download",
        "--no-warnings",
        "--no-playlist",
        *_cookie_args(cookie_browser, cookies_file),
        url,
    ]
    last_error = "Unknown error"
    last_kind = "ytdlp"
    unlock_attempted = False
    for attempt in range(retries + 1):
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise YtDlpError("Timed out while fetching info", kind="timeout") from exc
        except OSError as exc:
            raise YtDlpError(str(exc), kind="no_ytdlp") from exc

        combined_output = f"{result.stderr or ''}\n{result.stdout or ''}"
        if result.returncode != 0:
            last_error = _clean_error(result.stderr, result.stdout)
            last_kind = "keyring" if is_keyring_error(combined_output) else "ytdlp"
            if last_kind == "keyring" and cookie_browser != "file" and attempt < retries:
                if not unlock_attempted:
                    unlock_attempted = True
                    try_unlock_keyring(cookie_browser)
                time.sleep(retry_delay * (attempt + 1))
                continue
            raise YtDlpError(last_error, kind=last_kind)

        stdout = result.stdout or ""
        start = stdout.find("{")
        if start == -1:
            last_error = "yt-dlp returned no metadata"
            last_kind = "ytdlp"
            if (
                is_keyring_error(combined_output)
                and cookie_browser != "file"
                and attempt < retries
            ):
                if not unlock_attempted:
                    unlock_attempted = True
                    try_unlock_keyring(cookie_browser)
                time.sleep(retry_delay * (attempt + 1))
                continue
            raise YtDlpError(last_error, kind=last_kind)
        try:
            info, _ = json.JSONDecoder().raw_decode(stdout[start:])
        except ValueError as exc:
            raise YtDlpError("Could not parse yt-dlp output", kind="ytdlp") from exc
        if not isinstance(info, dict):
            raise YtDlpError("Unexpected yt-dlp output", kind="ytdlp")
        return info
    raise YtDlpError(last_error, kind=last_kind)


def _quality_tier(width: Any, height: int) -> int:
    """Return the familiar quality number, even for vertical Reels.

    A 1080×1920 Reel is universally called 1080p, not 1920p, so for portrait
    videos the smaller dimension is shown in the UI. The format selector still
    uses the real height reported by yt-dlp.
    """
    if isinstance(width, int) and width > 0:
        return min(width, height)
    return height


def build_quality_options(info: dict[str, Any]) -> list[QualityOption]:
    """Build a short, honest list of qualities from what the site offers."""
    formats = info.get("formats") or []
    # tier (shown in the dropdown) -> tallest real height to use in -f filters
    tiers: dict[int, int] = {}
    for fmt in formats:
        if not isinstance(fmt, dict):
            continue
        height = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if isinstance(height, int) and height > 0 and vcodec != "none":
            tier = _quality_tier(fmt.get("width"), height)
            tiers[tier] = max(tiers.get(tier, 0), height)
    top_height = info.get("height")
    if isinstance(top_height, int) and top_height > 0:
        tier = _quality_tier(info.get("width"), top_height)
        tiers.setdefault(tier, top_height)

    options = [QualityOption("best", "best", "bv*+ba/b")]
    for tier in sorted(tiers, reverse=True):
        raw_height = tiers[tier]
        selector = f"bv*[height<={raw_height}]+ba/b[height<={raw_height}]"
        options.append(QualityOption(f"{tier}p", "height", selector, height=tier))
    options.append(QualityOption("audio", "audio", "ba/b"))
    return options


# ---------------------------------------------------------------------------
# Download commands and output parsing
# ---------------------------------------------------------------------------


def build_download_command(
    ytdlp: str,
    url: str,
    out_dir: str,
    quality: QualityOption,
    cookie_browser: Optional[str] = "chrome",
    *,
    ffmpeg: bool = True,
    cookies_file: Optional[str] = None,
) -> list[str]:
    cmd = [
        ytdlp,
        "--newline",
        "--progress",
        "--no-playlist",
        "--no-warnings",
        "--no-simulate",
        "--socket-timeout",
        "20",
        "--retries",
        "10",
        "--fragment-retries",
        "10",
        "--progress-template",
        PROGRESS_TEMPLATE,
        "--print",
        f"after_move:{FILE_PREFIX}%(filepath)s",
        "-P",
        out_dir,
        "-o",
        OUTPUT_TEMPLATE,
        *_cookie_args(cookie_browser, cookies_file),
    ]
    if quality.kind == "best":
        cmd += ["-f", "bv*+ba/b"]
    elif quality.kind == "height" and quality.height:
        cmd += [
            "-f",
            f"bv*[height<={quality.height}]+ba/b[height<={quality.height}]",
        ]
    elif quality.kind == "audio":
        cmd += ["-f", "ba/b"]
        if ffmpeg:
            cmd += ["-x", "--audio-format", "mp3"]
    cmd.append(url)
    return cmd


def _to_float(value: str) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_progress_line(line: str) -> Optional[dict[str, Any]]:
    """Parse a ``download:`` progress line emitted by yt-dlp."""
    if not line.startswith(PROGRESS_PREFIX):
        return None
    parts = line[len(PROGRESS_PREFIX) :].split("|")
    if len(parts) < 5:
        return None
    downloaded = _to_float(parts[0].strip()) or 0.0
    total = _to_float(parts[1].strip())
    if not total:
        total = _to_float(parts[2].strip())
    percent: Optional[float] = None
    if total and total > 0:
        percent = max(0.0, min(100.0, downloaded / total * 100.0))
    speed = parts[3].strip()
    eta = parts[4].strip()
    if speed in ("NA", "None"):
        speed = ""
    if eta in ("NA", "None"):
        eta = ""
    return {
        "downloaded": int(downloaded),
        "total": int(total) if total else None,
        "percent": percent,
        "speed": speed,
        "eta": eta,
    }


def parse_output_line(line: str) -> tuple[str, Any]:
    """Classify one line printed by a running yt-dlp download."""
    stripped = line.strip("\r\n")
    if not stripped:
        return ("log", "")
    progress = parse_progress_line(stripped)
    if progress is not None:
        return ("progress", progress)
    if stripped.startswith(FILE_PREFIX):
        return ("file", stripped[len(FILE_PREFIX) :].strip())
    return ("log", stripped)


def fetch_thumbnail(url: str, timeout: int = 15, max_bytes: int = 4 * 1024 * 1024) -> bytes:
    """Download a thumbnail image (bounded size) for the preview card."""
    if not url:
        raise YtDlpError("No thumbnail URL", kind="network")
    try:
        with urllib.request.urlopen(_request(url), timeout=timeout) as resp:
            data = resp.read(max_bytes + 1)
    except Exception as exc:  # noqa: BLE001
        raise YtDlpError(str(exc), kind="network") from exc
    if len(data) > max_bytes:
        raise YtDlpError("Thumbnail is too large", kind="network")
    return data


def human_size(num_bytes: float) -> str:
    value = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TiB"
