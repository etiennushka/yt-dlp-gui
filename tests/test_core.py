"""Unit tests for the non-GUI parts of yt-dlp GUI (run: python3 -m unittest)."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ytdlp_gui import backend, config, i18n  # noqa: E402


class I18nTests(unittest.TestCase):
    def test_every_key_has_all_languages(self) -> None:
        for key, entry in i18n.TRANSLATIONS.items():
            for language in i18n.LANGUAGES:
                self.assertTrue(entry.get(language, "").strip(), f"{key} missing {language}")
            self.assertEqual(set(entry), set(i18n.LANGUAGES), f"extra language in {key}")

    def test_formatting_and_fallback(self) -> None:
        i18n.set_language("ru")
        self.assertIn("Загрузка", i18n.tr("download.status", percent="42"))
        self.assertEqual(i18n.tr("missing.key"), "missing.key")
        i18n.set_language("zh")
        self.assertIn("正在下载", i18n.tr("download.status", percent="42"))
        i18n.set_language("en")

    def test_resolve_language(self) -> None:
        self.assertEqual(i18n.resolve_language("ru"), "ru")
        self.assertEqual(i18n.resolve_language("zh"), "zh")
        with mock.patch.dict(os.environ, {"LC_ALL": "ru_RU.UTF-8"}, clear=False):
            self.assertEqual(i18n.resolve_language("system"), "ru")
        with mock.patch.dict(os.environ, {"LC_ALL": "", "LC_MESSAGES": "", "LANG": "zh_CN.UTF-8"}, clear=False):
            self.assertEqual(i18n.resolve_language("system"), "zh")
        with mock.patch.dict(os.environ, {"LC_ALL": "", "LC_MESSAGES": "", "LANG": "de_DE.UTF-8"}, clear=False):
            self.assertEqual(i18n.resolve_language("system"), "en")


class ConfigTests(unittest.TestCase):
    def test_settings_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            settings = config.Settings(path)
            settings.set("language", "ru")
            settings.set("cookie_browser", "firefox")
            settings.set("download_dir", "/tmp/videos")

            loaded = config.Settings(path)
            self.assertEqual(loaded.get("language"), "ru")
            self.assertEqual(loaded.get("cookie_browser"), "firefox")
            self.assertEqual(loaded.download_dir(), "/tmp/videos")

    def test_settings_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_text('{"language": "klingon", "cookie_browser": "netscape"}', encoding="utf-8")
            settings = config.Settings(path)
            self.assertEqual(settings.get("language"), "system")
            self.assertEqual(settings.get("cookie_browser"), "chrome")

    def test_history_prunes_and_orders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            history = config.History(path)
            for index in range(config.MAX_HISTORY + 5):
                history.add(f"Video {index}", f"/tmp/{index}.mp4", "Instagram")
            self.assertEqual(len(history.items), config.MAX_HISTORY)
            self.assertEqual(history.items[0]["title"], f"Video {config.MAX_HISTORY + 4}")
            self.assertEqual(len(history.recent()), config.HISTORY_VISIBLE)

            reloaded = config.History(path)
            self.assertEqual(len(reloaded.items), config.MAX_HISTORY)


class BackendTests(unittest.TestCase):
    def test_is_newer(self) -> None:
        self.assertTrue(backend.is_newer("2026.12.12", "2026.11.01"))
        self.assertFalse(backend.is_newer("2026.12.12", "2026.12.12"))
        self.assertTrue(backend.is_newer("2026.12.12", None))
        self.assertFalse(backend.is_newer(None, "2026.12.12"))

    def test_count_extractors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake-list"
            script.write_text(
                '#!/bin/sh\nprintf "youtube\\ninstagram\\ntiktok\\n"\n', encoding="utf-8"
            )
            script.chmod(0o755)
            self.assertEqual(backend.count_extractors(str(script)), 3)

    def test_quality_options(self) -> None:
        info = {
            "height": 720,
            "formats": [
                {"format_id": "a", "height": 720, "vcodec": None, "acodec": None},
                {"format_id": "v", "height": 720, "vcodec": "vp09", "acodec": "none"},
                {"format_id": "a1", "height": None, "vcodec": "none", "acodec": "mp4a"},
                {"format_id": "v2", "height": 1080, "vcodec": "avc1", "acodec": "none"},
            ],
        }
        options = backend.build_quality_options(info)
        self.assertEqual([option.id for option in options], ["best", "1080p", "720p", "audio"])
        self.assertEqual(options[0].selector, "bv*+ba/b")
        self.assertEqual(options[1].selector, "bv*[height<=1080]+ba/b[height<=1080]")
        self.assertEqual(options[3].kind, "audio")

    def test_quality_options_portrait_reels(self) -> None:
        info = {
            "formats": [
                {"height": 1280, "width": 720, "vcodec": "vp09", "acodec": "none"},
                {"height": 1920, "width": 1080, "vcodec": "vp09", "acodec": "none"},
                {"height": None, "width": None, "vcodec": "none", "acodec": "mp4a"},
            ]
        }
        options = backend.build_quality_options(info)
        self.assertEqual([option.id for option in options], ["best", "1080p", "720p", "audio"])
        self.assertEqual(options[1].height, 1080)
        self.assertEqual(options[1].selector, "bv*[height<=1920]+ba/b[height<=1920]")

    def test_quality_options_without_formats(self) -> None:
        options = backend.build_quality_options({})
        self.assertEqual([option.id for option in options], ["best", "audio"])

    def test_progress_parsing(self) -> None:
        line = "PROGRESS:1048576|NA|2097152|1.5MiB/s|00:05"
        parsed = backend.parse_progress_line(line)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["downloaded"], 1048576)
        self.assertEqual(parsed["total"], 2097152)
        self.assertAlmostEqual(parsed["percent"], 50.0)
        self.assertEqual(parsed["speed"], "1.5MiB/s")
        self.assertEqual(parsed["eta"], "00:05")
        self.assertIsNone(backend.parse_progress_line("not a progress line"))

        kind, value = backend.parse_output_line("FILE:/tmp/video.mp4")
        self.assertEqual((kind, value), ("file", "/tmp/video.mp4"))
        kind, value = backend.parse_output_line("[download] Destination: x.mp4")
        self.assertEqual(kind, "log")

    def test_download_command(self) -> None:
        quality = backend.QualityOption("720p", "height", "bv*[height<=720]+ba/b[height<=720]", 720)
        cmd = backend.build_download_command("yt-dlp", "https://example.com/v", "/tmp/out", quality, "chrome")
        self.assertIn("--cookies-from-browser", cmd)
        self.assertEqual(cmd[cmd.index("--cookies-from-browser") + 1], "chrome")
        self.assertIn("-P", cmd)
        self.assertEqual(cmd[cmd.index("-P") + 1], "/tmp/out")
        output_template = cmd[cmd.index("-o") + 1]
        self.assertEqual(output_template, "%(title).80s [%(id)s].%(ext)s")
        self.assertNotIn("/", output_template)
        self.assertNotIn("uploader", output_template)
        self.assertIn("bv*[height<=720]+ba/b[height<=720]", cmd)
        self.assertIn("--progress", cmd)
        self.assertTrue(any(arg.startswith("download:PROGRESS:") for arg in cmd))
        self.assertNotIn("-x", cmd)

        audio = backend.QualityOption("audio", "audio", "ba/b")
        cmd_audio = backend.build_download_command(
            "yt-dlp", "https://example.com/v", "/tmp/out", audio, "none", ffmpeg=True
        )
        self.assertNotIn("--cookies-from-browser", cmd_audio)
        self.assertIn("-x", cmd_audio)
        self.assertIn("mp3", cmd_audio)
        cmd_audio_plain = backend.build_download_command(
            "yt-dlp", "https://example.com/v", "/tmp/out", audio, "none", ffmpeg=False
        )
        self.assertNotIn("-x", cmd_audio_plain)

    def test_cookies_file_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cookie_file = Path(tmp) / "cookies.txt"
            cookie_file.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
            quality = backend.QualityOption("best", "best", "bv*+ba/b")
            cmd = backend.build_download_command(
                "yt-dlp", "https://example.com/v", "/tmp/out", quality, "file",
                ffmpeg=True, cookies_file=str(cookie_file),
            )
            self.assertIn("--cookies", cmd)
            self.assertEqual(cmd[cmd.index("--cookies") + 1], str(cookie_file))
            self.assertNotIn("--cookies-from-browser", cmd)
            missing = backend.build_download_command(
                "yt-dlp", "https://example.com/v", "/tmp/out", quality, "file",
                cookies_file=str(Path(tmp) / "do-not-exist.txt"),
            )
            self.assertNotIn("--cookies", missing)

    def test_transient_download_error_detection(self) -> None:
        self.assertTrue(backend.is_transient_download_error("Remote peer disconnected"))
        self.assertTrue(backend.is_transient_download_error("Read timed out"))
        self.assertFalse(backend.is_transient_download_error("HTTP Error 401: Unauthorized"))
        self.assertFalse(
            backend.is_transient_download_error(
                "ERROR: failed to read from keyring\nRemote peer disconnected"
            )
        )

    def test_fetch_info_success_and_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_script = Path(tmp) / "fake-ytdlp"
            ok_script.write_text(
                '#!/bin/sh\nprintf \'%s\\n\' \'{"title":"Demo","id":"abc","formats":[]}\'\n',
                encoding="utf-8",
            )
            ok_script.chmod(0o755)
            info = backend.fetch_info("https://example.com/v", "chrome", str(ok_script))
            self.assertEqual(info["title"], "Demo")

            err_script = Path(tmp) / "fake-error"
            err_script.write_text(
                '#!/bin/sh\necho "ERROR: [Instagram] Login required" >&2\nexit 1\n',
                encoding="utf-8",
            )
            err_script.chmod(0o755)
            with self.assertRaises(backend.YtDlpError) as ctx:
                backend.fetch_info("https://example.com/v", "chrome", str(err_script))
            self.assertIn("Login required", str(ctx.exception))

            with mock.patch.object(backend, "find_ytdlp", return_value=None):
                with self.assertRaises(backend.YtDlpError) as ctx:
                    backend.fetch_info("https://example.com/v", "chrome", None)
            self.assertEqual(ctx.exception.kind, "no_ytdlp")

    def test_fetch_info_retries_transient_keyring_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "attempted"
            script = Path(tmp) / "fake-keyring"
            script.write_text(
                "#!/bin/sh\n"
                f'if [ ! -f "{state}" ]; then\n'
                f'  touch "{state}"\n'
                '  echo "ERROR: failed to read from keyring" >&2\n'
                "  exit 1\n"
                "fi\n"
                'printf \'%s\\n\' \'{"title":"Recovered","id":"ok","formats":[]}\'\n',
                encoding="utf-8",
            )
            script.chmod(0o755)
            with mock.patch.object(backend, "try_unlock_keyring") as unlock:
                info = backend.fetch_info(
                    "https://example.com/v", "chrome", str(script), retries=2, retry_delay=0.01
                )
            self.assertEqual(info["title"], "Recovered")
            self.assertTrue(state.exists())
            self.assertEqual(unlock.call_count, 1)

    def test_persistent_keyring_error_has_kind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake-keyring-always"
            script.write_text(
                '#!/bin/sh\necho "ERROR: failed to read from keyring" >&2\nexit 1\n',
                encoding="utf-8",
            )
            script.chmod(0o755)
            with mock.patch.object(backend, "try_unlock_keyring"):
                with self.assertRaises(backend.YtDlpError) as ctx:
                    backend.fetch_info(
                        "https://example.com/v", "chrome", str(script), retries=1, retry_delay=0.01
                    )
            self.assertEqual(ctx.exception.kind, "keyring")
            self.assertTrue(backend.is_keyring_error(str(ctx.exception)))

    def test_keyring_error_before_site_401_is_not_lost(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake-keyring-and-401"
            script.write_text(
                "#!/bin/sh\n"
                'echo "ERROR: failed to read from keyring" >&2\n'
                'echo "ERROR: [Instagram] DgFmjNuRBNq: Video info extraction failed: '
                'HTTP Error 401: Unauthorized" >&2\n'
                "exit 1\n",
                encoding="utf-8",
            )
            script.chmod(0o755)
            with mock.patch.object(backend, "try_unlock_keyring"):
                with self.assertRaises(backend.YtDlpError) as ctx:
                    backend.fetch_info(
                        "https://example.com/v", "chrome", str(script), retries=0, retry_delay=0.0
                    )
            self.assertEqual(ctx.exception.kind, "keyring")
            self.assertIn("failed to read from keyring", str(ctx.exception))


class FakeResponse:
    def __init__(self, data: bytes, headers: dict[str, str] | None = None) -> None:
        self._data = data
        self._pos = 0
        self.headers = headers or {}

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            chunk = self._data[self._pos :]
            self._pos = len(self._data)
            return chunk
        chunk = self._data[self._pos : self._pos + size]
        self._pos += len(chunk)
        return chunk


class UpdaterTests(unittest.TestCase):
    def test_update_verifies_and_installs(self) -> None:
        payload = b"#!/bin/sh\necho fake yt-dlp\n"
        asset = backend.asset_name()
        checksum = hashlib.sha256(payload).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bin" / "yt-dlp"
            with mock.patch.object(backend, "get_latest_version", return_value="2099.01.01"), \
                 mock.patch.object(backend, "_download_checksums", return_value={asset: checksum}), \
                 mock.patch.object(
                     backend.urllib.request,
                     "urlopen",
                     return_value=FakeResponse(payload, {"Content-Length": str(len(payload))}),
                 ) as urlopen:
                version, path = backend.update_ytdlp(dest=dest)

            self.assertEqual(version, "2099.01.01")
            self.assertEqual(path, dest)
            self.assertEqual(dest.read_bytes(), payload)
            self.assertTrue(os.access(dest, os.X_OK))
            urlopen.assert_called_once()
            self.assertEqual(list(dest.parent.glob(".yt-dlp.*.download")), [])

    def test_update_rejects_bad_checksum(self) -> None:
        payload = b"tampered"
        asset = backend.asset_name()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bin" / "yt-dlp"
            with mock.patch.object(backend, "get_latest_version", return_value="2099.01.01"), \
                 mock.patch.object(backend, "_download_checksums", return_value={asset: "0" * 64}), \
                 mock.patch.object(
                     backend.urllib.request,
                     "urlopen",
                     return_value=FakeResponse(payload),
                 ):
                with self.assertRaises(backend.YtDlpError) as ctx:
                    backend.update_ytdlp(dest=dest)

            self.assertEqual(ctx.exception.kind, "checksum")
            self.assertFalse(dest.exists())
            self.assertEqual(list(dest.parent.glob(".yt-dlp.*.download")), [])


if __name__ == "__main__":
    unittest.main()
