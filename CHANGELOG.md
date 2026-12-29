# Changelog

All notable changes to this project are documented in this file.

## [0.2.0] — 2026-12-29

### Added

- **Cookies file mode**: the Browser cookies dropdown now offers **Cookies file
  (cookies.txt)**. It passes `--cookies` to yt-dlp and works without the system
  keyring — useful when GNOME Keyring keeps locking or restarting.
- Localized, friendlier error messages for keyring failures, `401 Unauthorized`,
  interrupted network connections and a missing `cookies.txt` file.

### Changed

- A `failed to read from keyring` error is now detected anywhere in yt-dlp output,
  even when yt-dlp follows it with `HTTP Error 401: Unauthorized`.
- Before retrying a keyring failure, the app asks GNOME Keyring to unlock the login
  collection via `secret-tool` (one attempt per check, with a password prompt when
  needed) and retries several times.
- yt-dlp downloads now pass `--retries 10`, `--fragment-retries 10` and
  `--socket-timeout 20`.

### Fixed

- Interrupted downloads (`Remote peer disconnected`, timeouts, connection resets)
  are retried automatically up to two times; progress and cancel keep working while
  a retry is pending.
- Extended the test suite to 21 tests.

## [0.1.0] — 2026-12-28

### Added

- Native GTK4 / libadwaita interface with a soft monochrome card design.
- Paste → Check → Download flow with clipboard paste button.
- Real quality selection built from the formats yt-dlp reports (including portrait
  Reels, where 1080×1920 is shown as 1080p).
- Audio-only download as MP3 (requires ffmpeg).
- Metadata preview: title, author, duration, extractor and thumbnail.
- Folder picker with remembered download directory; files are saved directly into
  the selected folder without per-channel subfolders.
- Browser cookie import (Chrome, Chromium, Firefox, Brave, Edge, Opera, Vivaldi).
- Self-updating yt-dlp engine: downloads the official standalone binary from GitHub,
  verifies SHA-256 against `SHA2-256SUMS` and replaces it atomically.
- Progress bar with speed, ETA and cancel; completion toast and download history.
- Supported sites window with categories, requirements and limitations.
- English, Russian and Chinese interface with live language switching.
- Desktop entry, AppStream metadata, SVG icon, install script and README in three
  languages.

[0.2.0]: https://github.com/etiennushka/yt-dlp-gui/releases/tag/v0.2.0
[0.1.0]: https://github.com/etiennushka/yt-dlp-gui/releases/tag/v0.1.0
