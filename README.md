# yt-dlp GUI

**English** | [Русский](README.ru.md) | [中文](README.zh.md)

A lightweight native **GTK4 / libadwaita** front-end for [yt-dlp](https://github.com/yt-dlp/yt-dlp).
Paste a link, pick the quality, choose a folder — and download video or audio from
YouTube, VK, TikTok, Instagram and thousands of other sites.

![yt-dlp GUI main window](docs/screenshot.png)

The interface follows a soft monochrome card style: white rounded cards on a pale
lavender-grey background, dark hero panels and black pill buttons.

![License](https://img.shields.io/badge/license-MIT-black)
![Version](https://img.shields.io/badge/version-0.2.0-black)
![Python](https://img.shields.io/badge/python-3.10%2B-black)
![GTK](https://img.shields.io/badge/GTK-4-black)

## Features

- **Paste → Check → Download** flow with a paste-from-clipboard button.
- **Real quality choices** built from the formats yt-dlp reports for the link
  (for example `1080p`, `720p`, … plus audio-only MP3). Portrait Reels are labelled
  by their familiar quality number (1080×1920 → `1080p`).
- **Metadata preview** — title, author, duration, extractor and thumbnail.
- **Folder picker** with a remembered download directory. Files are saved directly
  into the selected folder — no extra per-channel or per-uploader subfolders.
- **Browser cookies** — reads cookies from Chrome, Chromium, Firefox, Brave, Edge,
  Opera or Vivaldi, so sites that require a login work. Alternatively choose an
  exported Netscape `cookies.txt` file — it works without the system keyring.
- **Supported sites window** — a separate reference window with categories of
  supported services, what some sites need (cookies, ffmpeg, Deno) and what is not
  supported (DRM services, Threads, playlists, private content without access).
- **Self-updating yt-dlp** — downloads the official standalone Linux binary from
  GitHub, verifies its SHA-256 checksum against `SHA2-256SUMS` and stores it in
  `~/.local/share/yt-dlp-gui/bin/yt-dlp`. No root, no pip and no system package
  needed; the app prefers this copy over a system `yt-dlp`.
- **Progress, speed, ETA and cancel**, plus a toast and a history entry when finished.
- **Three languages** — English, Русский, 中文 — with a live language switcher
  (the system language is detected automatically).
- **Resilient cookies** — transient keyring errors are retried automatically and
  explained in plain language if the keyring stays unavailable.
- **No telemetry**, no daemon, no network requests except to the site being
  downloaded and to GitHub for yt-dlp updates.

## Requirements

- Linux with a Wayland or X11 session
- Python 3.10+
- PyGObject, GTK 4.10+ and libadwaita 1.4+
- `ffmpeg` (optional: merging separate video/audio streams and MP3 extraction)
- Deno or another JavaScript runtime supported by yt-dlp (optional, but recommended
  for full YouTube support — yt-dlp uses it to solve YouTube's JavaScript challenges)

Arch Linux:

```bash
sudo pacman -S python-gobject gtk4 libadwaita ffmpeg deno
```

Debian / Ubuntu:

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg
# Deno: https://docs.deno.com/runtime/getting_started/installation/
```

Fedora:

```bash
sudo dnf install python3-gobject gtk4 libadwaita ffmpeg
# Deno: https://docs.deno.com/runtime/getting_started/installation/
```

`yt-dlp` itself does not need to be installed: the app offers a one-click download
of the official standalone binary on first launch and keeps it updated.

## Run from source

```bash
git clone https://github.com/etiennushka/yt-dlp-gui.git
cd yt-dlp-gui
chmod +x yt-dlp-gui
./yt-dlp-gui
```

or

```bash
python3 -m ytdlp_gui
```

On the very first launch open the **yt-dlp engine** card on the right and press
**Install yt-dlp** (or **Update yt-dlp**).

## Install for the current user

```bash
./scripts/install.sh
```

The script copies the application to `~/.local/share/yt-dlp-gui`, installs the
launcher to `~/.local/bin/yt-dlp-gui`, and adds the desktop entry, icon and
AppStream metadata to `~/.local/share`. Make sure `~/.local/bin` is in your `PATH`.
Afterwards launch **yt-dlp GUI** from your application menu.

### Uninstall

```bash
rm -rf ~/.local/share/yt-dlp-gui ~/.local/bin/yt-dlp-gui \
       ~/.local/share/applications/io.github.etiennushka.YtDlpGui.desktop \
       ~/.local/share/icons/hicolor/scalable/apps/io.github.etiennushka.YtDlpGui.svg \
       ~/.local/share/metainfo/io.github.etiennushka.YtDlpGui.metainfo.xml \
       ~/.config/yt-dlp-gui
```

Downloaded videos and the yt-dlp binary in `~/.local/share/yt-dlp-gui` are removed
with the same command.

## Supported sites

The application passes the link to yt-dlp, so every site supported by yt-dlp works
with the same interface. Popular examples:

- **Video & social networks** — YouTube, TikTok, Twitter/X, Facebook, Reddit, Vimeo,
  Twitch, Dailymotion, Rumble, PeerTube, Bilibili, Weibo, Douyin
- **Russia & CIS** — VK Video, Rutube
- **Instagram** — individual posts and Reels (with browser cookies)
- **Audio & podcasts** — SoundCloud, Bandcamp, Mixcloud, Archive.org, podcasts
- **Direct links & media sites** — MP4/WebM, M3U8/HLS, MP3 and thousands of news and
  media pages via the generic extractor

The **Supported sites** card in the main window opens a dedicated window with
categories, requirements and limitations.

### What is not supported

- **DRM-protected services** such as Netflix, Spotify, Disney+, Prime Video,
  Apple Music/TV or HBO Max — yt-dlp does not bypass DRM.
- **Threads** — there is no yt-dlp extractor for it yet.
- **Playlists and whole profiles** — the app downloads one video per link;
  playlists and bulk profile downloads are not supported yet.
- **Private content without access** — private accounts, stories and videos need
  permission or valid cookies.

## Using sites that require a sign-in

Instagram is a typical example: individual Reels and posts work with Chrome cookies.

1. Sign in to the site in Chrome (or another browser from the list).
2. In **Settings → Browser cookies** choose that browser (Chrome is the default).
3. Paste the link and press **Check**.

If the system keyring was just restarted or is locked, yt-dlp may fail to read the
cookies. The app asks GNOME Keyring to unlock, retries automatically and shows a
clear message if the keyring stays unavailable.

If GNOME Keyring keeps locking or crashing in your session, choose **Cookies file
(cookies.txt)** in the **Browser cookies** dropdown and pick a cookies file exported
from your browser in Netscape format. This mode does not touch the system keyring at
all.

## How yt-dlp updates work

The **yt-dlp engine** card shows the installed and latest versions.
Click **Check for updates** or **Update yt-dlp**:

1. The latest release tag is resolved from the GitHub redirect (no API rate limits).
2. The standalone asset for your architecture (`yt-dlp_linux`, `yt-dlp_linux_aarch64`
   or the universal `yt-dlp`) is downloaded to a temporary file.
3. Its SHA-256 is checked against GitHub's `SHA2-256SUMS`.
4. The file is atomically moved to `~/.local/share/yt-dlp-gui/bin/yt-dlp` and made
   executable.

## Troubleshooting

- **YouTube only shows low formats or asks to sign in** — install Deno and make sure
  you are signed in to YouTube in the browser selected under **Browser cookies**.
  yt-dlp needs a JavaScript runtime to solve YouTube's challenges.
- **`failed to read from keyring`** — the system keyring (GNOME Keyring / KWallet)
  is locked or was restarted. Wait a few seconds, unlock the keyring and press
  **Check** again; the app also retries automatically. If it keeps happening,
  switch to a `cookies.txt` file under **Browser cookies**.
- **`Remote peer disconnected` / interrupted download** — a network hiccup between
  you and the media server. The app retries the download automatically twice; if it
  still fails, check your connection and press **Download** again.
- **A site asks for login** — choose the browser where you are signed in under
  **Browser cookies**, then press **Check** again.
- **Missing tools** — install `ffmpeg` for MP3 and merged formats, and `deno` for
  YouTube. The **Supported sites** window lists what each feature needs.

## Project layout

```
ytdlp_gui/
  app.py           Adw.Application entry point, CSS and icon loading
  window.py        main GTK4/libadwaita window and UI logic
  sites_window.py  supported sites reference window
  backend.py       locating/updating yt-dlp, metadata, download commands, parsing
  config.py        settings, history, XDG paths
  i18n.py          English / Russian / Chinese translations
  style.css        soft monochrome card theme
data/              desktop entry, AppStream metadata, icon
docs/              screenshots for README
scripts/           install.sh
tests/             unit tests for core logic
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## Translating

All strings live in `ytdlp_gui/i18n.py` as a flat dictionary keyed by message id.
To add a language, add its code to `LANGUAGES` / `LANGUAGE_CHOICES` and provide a
translation for every key (the test suite checks that no key is missing).

## Contributing

Issues and pull requests are welcome. Please keep the UI style consistent with
`style.css`, run the tests and check that all three languages still pass
`test_every_key_has_all_languages`.

## License

[MIT](LICENSE) © 2026 etiennushka.

This project is not affiliated with yt-dlp, Google, Meta or any site it can download
from. Please respect copyright and the terms of service of the sites you use, and
only download content you have the right to save.
