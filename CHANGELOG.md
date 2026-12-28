# Changelog

All notable changes to this project are documented in this file.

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
- Retry for transient keyring errors with a clear localized message.
- Desktop entry, AppStream metadata, SVG icon, install script, README in three
  languages and 18 unit tests.

[0.1.0]: https://github.com/etiennushka/yt-dlp-gui/releases/tag/v0.1.0
