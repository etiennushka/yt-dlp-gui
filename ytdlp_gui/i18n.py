"""Tiny dependency-free translation layer (English, Russian, Chinese)."""

from __future__ import annotations

import os
from typing import Any

LANGUAGES = ("en", "ru", "zh")
LANGUAGE_CHOICES = ("system", "en", "ru", "zh")

TRANSLATIONS: dict[str, dict[str, str]] = {
    # Application
    "app.title": {
        "en": "yt-dlp GUI",
        "ru": "yt-dlp GUI",
        "zh": "yt-dlp GUI",
    },
    "app.subtitle": {
        "en": "Video and audio from YouTube, VK, TikTok, Instagram and thousands of other sites.",
        "ru": "Видео и аудио с YouTube, VK, TikTok, Instagram и тысяч других сайтов.",
        "zh": "从 YouTube、VK、TikTok、Instagram 及数千个其他网站下载视频和音频。",
    },
    # Language selector
    "lang.system": {"en": "System", "ru": "Системный", "zh": "跟随系统"},
    "lang.en": {"en": "English", "ru": "English", "zh": "English"},
    "lang.ru": {"en": "Русский", "ru": "Русский", "zh": "Русский"},
    "lang.zh": {"en": "中文", "ru": "中文", "zh": "中文"},
    # Download section
    "section.download.title": {
        "en": "Download video",
        "ru": "Скачать видео",
        "zh": "下载视频",
    },
    "section.download.subtitle": {
        "en": "Paste a link to a video, Short, post or audio track.",
        "ru": "Вставьте ссылку на видео, Shorts, пост или аудио.",
        "zh": "粘贴视频、Shorts、帖子或音频的链接。",
    },
    "url.placeholder": {
        "en": "https://…",
        "ru": "https://…",
        "zh": "https://…",
    },
    "url.paste": {"en": "Paste", "ru": "Вставить", "zh": "粘贴"},
    "url.paste_tooltip": {
        "en": "Paste a link from the clipboard",
        "ru": "Вставить ссылку из буфера обмена",
        "zh": "从剪贴板粘贴链接",
    },
    "url.check": {"en": "Check", "ru": "Проверить", "zh": "解析"},
    "url.checking": {"en": "Checking…", "ru": "Проверяю…", "zh": "解析中…"},
    "url.check_tooltip": {
        "en": "Fetch the title and available qualities",
        "ru": "Узнать название и доступные качества",
        "zh": "获取标题和可用画质",
    },
    "url.empty_error": {
        "en": "Paste a link first.",
        "ru": "Сначала вставьте ссылку.",
        "zh": "请先粘贴链接。",
    },
    "url.invalid_error": {
        "en": "This does not look like a link. It should start with http:// or https://.",
        "ru": "Это не похоже на ссылку. Она должна начинаться с http:// или https://.",
        "zh": "这看起来不是链接，应以 http:// 或 https:// 开头。",
    },
    "toast.clipboard_empty": {
        "en": "Clipboard is empty.",
        "ru": "Буфер обмена пуст.",
        "zh": "剪贴板为空。",
    },
    # Hero card
    "hero.empty.title": {
        "en": "Ready when you are",
        "ru": "Готово к загрузке",
        "zh": "准备就绪",
    },
    "hero.empty.subtitle": {
        "en": "Paste a link above and press “Check” to see the title, author and available qualities.",
        "ru": "Вставьте ссылку выше и нажмите «Проверить» — покажу название, автора и доступные качества.",
        "zh": "在上方粘贴链接并点击“解析”，即可查看标题、作者和可用画质。",
    },
    "hero.checking.title": {
        "en": "Fetching info…",
        "ru": "Получаю информацию…",
        "zh": "正在获取信息…",
    },
    "hero.checking.subtitle": {
        "en": "This usually takes a few seconds.",
        "ru": "Обычно это занимает несколько секунд.",
        "zh": "通常只需几秒钟。",
    },
    "hero.by": {"en": "by {uploader}", "ru": "автор: {uploader}", "zh": "作者：{uploader}"},
    # Quality
    "quality.label": {"en": "Quality", "ru": "Качество", "zh": "画质"},
    "quality.best": {
        "en": "Best available",
        "ru": "Лучшее качество",
        "zh": "最佳画质",
    },
    "quality.audio": {
        "en": "Audio only (MP3)",
        "ru": "Только аудио (MP3)",
        "zh": "仅音频（MP3）",
    },
    "quality.audio_original": {
        "en": "Audio only",
        "ru": "Только аудио",
        "zh": "仅音频",
    },
    "quality.loading": {
        "en": "Checking…",
        "ru": "Определяю…",
        "zh": "检测中…",
    },
    # Folder
    "folder.label": {"en": "Save to", "ru": "Папка сохранения", "zh": "保存到"},
    "folder.choose": {"en": "Choose", "ru": "Выбрать", "zh": "选择"},
    "folder.open": {"en": "Open", "ru": "Открыть", "zh": "打开"},
    "folder.dialog_title": {
        "en": "Choose download folder",
        "ru": "Выберите папку для загрузок",
        "zh": "选择下载文件夹",
    },
    # Cookies
    "cookies.label": {
        "en": "Browser cookies",
        "ru": "Cookies из браузера",
        "zh": "浏览器 Cookies",
    },
    "cookies.none": {"en": "Don’t use", "ru": "Не использовать", "zh": "不使用"},
    "cookies.hint": {
        "en": "Used to sign in to sites that require an account, such as private videos or member-only content. Pick the browser where you are logged in.",
        "ru": "Нужны для сайтов, где требуется аккаунт: приватные видео, закрытые публикации и т. п. Выберите браузер, в котором вы вошли.",
        "zh": "用于需要登录的网站，例如私密视频或仅会员可见的内容。请选择已登录账号的浏览器。",
    },
    "cookies.file": {
        "en": "Cookies file (cookies.txt)",
        "ru": "Файл cookies.txt",
        "zh": "Cookies 文件（cookies.txt）",
    },
    "cookies.no_file": {
        "en": "No file selected",
        "ru": "Файл не выбран",
        "zh": "未选择文件",
    },
    "cookies.choose_file": {
        "en": "Choose file",
        "ru": "Выбрать файл",
        "zh": "选择文件",
    },
    "cookies.file_dialog_title": {
        "en": "Choose a cookies.txt file",
        "ru": "Выберите файл cookies.txt",
        "zh": "选择 cookies.txt 文件",
    },
    "cookies.file_hint": {
        "en": "Netscape-format cookies.txt exported from a browser. Works without the system keyring.",
        "ru": "Файл cookies.txt в формате Netscape, экспортированный из браузера. Работает без системного keyring.",
        "zh": "从浏览器导出的 Netscape 格式 cookies.txt。无需系统密钥环。",
    },
    # Download process
    "download.button": {"en": "Download", "ru": "Скачать", "zh": "下载"},
    "download.cancel": {
        "en": "Cancel download",
        "ru": "Отменить загрузку",
        "zh": "取消下载",
    },
    "download.preparing": {
        "en": "Preparing download…",
        "ru": "Подготовка загрузки…",
        "zh": "正在准备下载…",
    },
    "download.status": {
        "en": "Downloading… {percent}%",
        "ru": "Загрузка… {percent}%",
        "zh": "正在下载… {percent}%",
    },
    "download.status_unknown": {
        "en": "Downloading…",
        "ru": "Загрузка…",
        "zh": "正在下载…",
    },
    "download.eta": {"en": "ETA {eta}", "ru": "осталось {eta}", "zh": "剩余 {eta}"},
    "download.cancelling": {
        "en": "Cancelling…",
        "ru": "Отменяю…",
        "zh": "正在取消…",
    },
    "download.cancelled": {
        "en": "Download cancelled.",
        "ru": "Загрузка отменена.",
        "zh": "下载已取消。",
    },
    "download.retrying": {
        "en": "Connection interrupted, retrying… ({attempt}/{total})",
        "ru": "Соединение прервалось, повторяю попытку… ({attempt}/{total})",
        "zh": "连接中断，正在重试…（{attempt}/{total}）",
    },
    "download.done": {"en": "Done · {name}", "ru": "Готово · {name}", "zh": "完成 · {name}"},
    "toast.done_title": {
        "en": "Download complete",
        "ru": "Загрузка завершена",
        "zh": "下载完成",
    },
    "download.failed": {
        "en": "Download failed: {message}",
        "ru": "Ошибка загрузки: {message}",
        "zh": "下载失败：{message}",
    },
    "download.open_folder": {
        "en": "Open folder",
        "ru": "Открыть папку",
        "zh": "打开文件夹",
    },
    "download.unknown_error": {
        "en": "Unknown error",
        "ru": "Неизвестная ошибка",
        "zh": "未知错误",
    },
    "download.error_hint": {
        "en": "Check your internet connection and make sure you are signed in to the site in the selected browser.",
        "ru": "Проверьте подключение к интернету и убедитесь, что вы вошли на сайт в выбранном браузере.",
        "zh": "请检查网络连接，并确认已在所选浏览器中登录该网站。",
    },
    "download.no_ytdlp": {
        "en": "yt-dlp is not installed yet. Install it in the panel on the right.",
        "ru": "yt-dlp ещё не установлен. Установите его в панели справа.",
        "zh": "尚未安装 yt-dlp，请在右侧面板中安装。",
    },
    "toast.folder_error": {
        "en": "Cannot create folder: {error}",
        "ru": "Не удалось создать папку: {error}",
        "zh": "无法创建文件夹：{error}",
    },
    "toast.open_folder_error": {
        "en": "Could not open the folder.",
        "ru": "Не удалось открыть папку.",
        "zh": "无法打开文件夹。",
    },
    "error.prefix": {"en": "Error: {message}", "ru": "Ошибка: {message}", "zh": "错误：{message}"},
    "error.keyring": {
        "en": "Could not read cookies from the selected browser: the system keyring is locked or was just restarted. Wait a few seconds or unlock the keyring, then try again.",
        "ru": "Не удалось прочитать cookies из выбранного браузера: системное хранилище ключей (keyring) заблокировано или только что перезапустилось. Подождите несколько секунд или разблокируйте keyring и попробуйте снова.",
        "zh": "无法从所选浏览器读取 Cookies：系统密钥环已锁定或刚刚重启。请稍等几秒或解锁密钥环后重试。",
    },
    "error.unauthorized": {
        "en": "The site rejected the request (401 Unauthorized). Sign in again in the browser selected under Browser cookies, then press Check.",
        "ru": "Сайт отклонил запрос (401 Unauthorized). Войдите в аккаунт заново в браузере, выбранном в «Cookies из браузера», и нажмите «Проверить».",
        "zh": "网站拒绝了请求（401 Unauthorized）。请在“浏览器 Cookies”所选的浏览器中重新登录，然后点击“解析”。",
    },
    "error.network_interrupted": {
        "en": "The connection to the server was interrupted. Check your internet connection and try downloading again.",
        "ru": "Соединение с сервером прервалось. Проверьте подключение к интернету и попробуйте скачать ещё раз.",
        "zh": "与服务器的连接中断。请检查网络连接后重新下载。",
    },
    "error.cookies_file": {
        "en": "Choose a cookies.txt file in the settings card first.",
        "ru": "Сначала выберите файл cookies.txt в карточке настроек.",
        "zh": "请先在设置卡片中选择 cookies.txt 文件。",
    },
    # yt-dlp card
    "ytdlp.card.title": {"en": "yt-dlp engine", "ru": "Движок yt-dlp", "zh": "yt-dlp 引擎"},
    "ytdlp.card.subtitle": {
        "en": "The downloader that does the actual work.",
        "ru": "Загрузчик, который выполняет всю работу.",
        "zh": "实际执行下载的核心工具。",
    },
    "ytdlp.version.installed": {
        "en": "Installed",
        "ru": "Установлена",
        "zh": "已安装版本",
    },
    "ytdlp.version.latest": {"en": "Latest", "ru": "Последняя", "zh": "最新版本"},
    "ytdlp.version.none": {
        "en": "Not installed",
        "ru": "Не установлен",
        "zh": "未安装",
    },
    "ytdlp.version.checking": {"en": "Checking…", "ru": "Проверяю…", "zh": "检查中…"},
    "ytdlp.update.check": {
        "en": "Check for updates",
        "ru": "Проверить обновления",
        "zh": "检查更新",
    },
    "ytdlp.update.checking": {
        "en": "Checking for updates…",
        "ru": "Проверяю обновления…",
        "zh": "正在检查更新…",
    },
    "ytdlp.update.install": {
        "en": "Install yt-dlp",
        "ru": "Установить yt-dlp",
        "zh": "安装 yt-dlp",
    },
    "ytdlp.update.update": {
        "en": "Update yt-dlp",
        "ru": "Обновить yt-dlp",
        "zh": "更新 yt-dlp",
    },
    "ytdlp.update.updating": {"en": "Updating…", "ru": "Обновляю…", "zh": "正在更新…"},
    "ytdlp.update.up_to_date": {
        "en": "Up to date",
        "ru": "Актуальная версия",
        "zh": "已是最新版本",
    },
    "ytdlp.update.available": {
        "en": "Update available: {version}",
        "ru": "Доступно обновление: {version}",
        "zh": "有可用更新：{version}",
    },
    "ytdlp.update.done": {
        "en": "yt-dlp updated to {version}",
        "ru": "yt-dlp обновлён до {version}",
        "zh": "yt-dlp 已更新至 {version}",
    },
    "ytdlp.update.failed": {
        "en": "Could not update yt-dlp: {message}",
        "ru": "Не удалось обновить yt-dlp: {message}",
        "zh": "无法更新 yt-dlp：{message}",
    },
    "ytdlp.update.progress": {
        "en": "Downloading yt-dlp… {percent}%",
        "ru": "Скачиваю yt-dlp… {percent}%",
        "zh": "正在下载 yt-dlp… {percent}%",
    },
    "ytdlp.update.progress_bytes": {
        "en": "{downloaded} / {total}",
        "ru": "{downloaded} / {total}",
        "zh": "{downloaded} / {total}",
    },
    "ytdlp.update.verifying": {
        "en": "Verifying checksum…",
        "ru": "Проверяю контрольную сумму…",
        "zh": "正在校验文件…",
    },
    "ytdlp.update.network_error": {
        "en": "Could not reach GitHub. Check your internet connection.",
        "ru": "Не удалось связаться с GitHub. Проверьте подключение к интернету.",
        "zh": "无法连接 GitHub，请检查网络连接。",
    },
    "ytdlp.update.checksum_error": {
        "en": "Downloaded file failed verification.",
        "ru": "Скачанный файл не прошёл проверку.",
        "zh": "下载的文件校验失败。",
    },
    "ytdlp.update.no_release": {
        "en": "No release information found.",
        "ru": "Не удалось определить последнюю версию.",
        "zh": "未找到发布信息。",
    },
    # History
    "history.title": {"en": "Recent downloads", "ru": "Недавние загрузки", "zh": "最近下载"},
    "history.empty": {
        "en": "Nothing downloaded yet.",
        "ru": "Пока ничего не скачано.",
        "zh": "还没有下载记录。",
    },
    # Settings / tips
    "settings.title": {"en": "Settings", "ru": "Настройки", "zh": "设置"},
    "settings.language": {
        "en": "Interface language",
        "ru": "Язык интерфейса",
        "zh": "界面语言",
    },
    "tip.title": {
        "en": "Supported sites",
        "ru": "Поддерживаемые сайты",
        "zh": "支持的网站",
    },
    "tip.text": {
        "en": "Wondering whether a site is supported? Open the list with categories, requirements and DRM limitations.",
        "ru": "Не знаете, поддерживается ли сайт? Откройте список по категориям — там же требования и ограничения (DRM).",
        "zh": "想知道某个网站是否支持？打开分类列表，里面还有使用要求和 DRM 限制。",
    },
    "tip.button": {
        "en": "Open the list",
        "ru": "Открыть список",
        "zh": "打开列表",
    },
    # Supported sites window
    "sites.title": {
        "en": "Supported sites",
        "ru": "Поддерживаемые сайты",
        "zh": "支持的网站",
    },
    "sites.subtitle": {
        "en": "What you can download, what it needs and what is not supported.",
        "ru": "Что можно скачать, что для этого нужно и что не поддерживается.",
        "zh": "可以下载什么、需要哪些条件，以及哪些内容不支持。",
    },
    "sites.hero.title_unknown": {
        "en": "1,700+ sites supported",
        "ru": "Поддерживается более 1700 сайтов",
        "zh": "支持 1700 多个网站",
    },
    "sites.hero.title": {
        "en": "The installed yt-dlp knows {count} extractors",
        "ru": "В установленном yt-dlp — {count} экстракторов",
        "zh": "已安装的 yt-dlp 包含 {count} 个提取器",
    },
    "sites.hero.subtitle": {
        "en": "The list grows with every yt-dlp update. Update the engine in the main window to support new sites and formats.",
        "ru": "Список растёт с каждым обновлением yt-dlp. Обновляйте движок в главном окне, чтобы появлялись новые сайты и форматы.",
        "zh": "列表会随 yt-dlp 更新而增长。请在主窗口更新引擎，以支持新的网站和格式。",
    },
    "sites.section.can": {
        "en": "Where you can download",
        "ru": "Откуда можно скачивать",
        "zh": "可以下载的来源",
    },
    "sites.section.need": {
        "en": "What some sites require",
        "ru": "Что нужно для некоторых сайтов",
        "zh": "部分网站所需条件",
    },
    "sites.section.cannot": {
        "en": "What is not supported",
        "ru": "Что не поддерживается",
        "zh": "不支持的内容",
    },
    "sites.chip.podcasts": {"en": "Podcasts", "ru": "Подкасты", "zh": "播客"},
    "sites.chip.news": {
        "en": "News & media sites",
        "ru": "Новости и медиа",
        "zh": "新闻与媒体网站",
    },
    "sites.chip.reels_posts": {
        "en": "Reels & posts",
        "ru": "Reels и посты",
        "zh": "Reels 和帖子",
    },
    "sites.cat.video.title": {
        "en": "Video & social networks",
        "ru": "Видео и соцсети",
        "zh": "视频与社交网络",
    },
    "sites.cat.video.desc": {
        "en": "Single videos, Shorts, clips and posts. Paste one link at a time.",
        "ru": "Отдельные видео, Shorts, клипы и посты. Вставляйте по одной ссылке.",
        "zh": "单个视频、Shorts、短片和帖子，每次粘贴一个链接。",
    },
    "sites.cat.ru.title": {
        "en": "Russia & CIS",
        "ru": "Россия и СНГ",
        "zh": "俄罗斯与独联体",
    },
    "sites.cat.ru.desc": {
        "en": "VK Video and Rutube are supported. Other local services depend on yt-dlp.",
        "ru": "VK Video и Rutube поддерживаются. Остальные локальные сервисы — как позволит yt-dlp.",
        "zh": "支持 VK Video 和 Rutube，其他本地服务取决于 yt-dlp。",
    },
    "sites.cat.instagram.title": {
        "en": "Instagram",
        "ru": "Instagram",
        "zh": "Instagram",
    },
    "sites.cat.instagram.desc": {
        "en": "Individual posts and Reels work with Chrome cookies. Whole profiles are currently limited upstream by yt-dlp.",
        "ru": "Отдельные посты и Reels работают с cookies Chrome. Целые профили сейчас ограничены на стороне yt-dlp.",
        "zh": "单个帖子和 Reels 配合 Chrome Cookies 可用；整个主页目前受 yt-dlp 上游限制。",
    },
    "sites.cat.audio.title": {
        "en": "Audio & podcasts",
        "ru": "Аудио и подкасты",
        "zh": "音频与播客",
    },
    "sites.cat.audio.desc": {
        "en": "Choose “Audio only (MP3)” in the quality list.",
        "ru": "Выберите «Только аудио (MP3)» в списке качества.",
        "zh": "在画质列表中选择“仅音频（MP3）”。",
    },
    "sites.cat.direct.title": {
        "en": "Direct links & media sites",
        "ru": "Прямые ссылки и медиасайты",
        "zh": "直链与媒体网站",
    },
    "sites.cat.direct.desc": {
        "en": "Direct MP4, M3U8 and MP3 links and thousands of news and media pages via the generic extractor.",
        "ru": "Прямые ссылки MP4, M3U8 и MP3, а также тысячи новостных и медиастраниц через универсальный экстрактор.",
        "zh": "通过通用提取器支持 MP4、M3U8、MP3 直链以及数千个新闻和媒体页面。",
    },
    "sites.need.cookies.title": {
        "en": "Browser cookies",
        "ru": "Cookies из браузера",
        "zh": "浏览器 Cookies",
    },
    "sites.need.cookies.desc": {
        "en": "For sites with a login: Instagram, private videos, age-restricted content. Pick your browser or a cookies.txt file in the settings card on the main window.",
        "ru": "Для сайтов со входом: Instagram, приватные видео, возрастные ограничения. Выберите браузер или файл cookies.txt в карточке настроек главного окна.",
        "zh": "用于需要登录的网站：Instagram、私密视频、年龄限制内容。请在主窗口设置卡片中选择浏览器或 cookies.txt 文件。",
    },
    "sites.need.ffmpeg.title": {"en": "ffmpeg", "ru": "ffmpeg", "zh": "ffmpeg"},
    "sites.need.ffmpeg.desc": {
        "en": "Merges separate video and audio streams and converts audio to MP3.",
        "ru": "Склеивает раздельные видеодорожку и аудио, конвертирует звук в MP3.",
        "zh": "用于合并分离的视频和音频流，并将音频转换为 MP3。",
    },
    "sites.need.deno.title": {
        "en": "Deno (JavaScript runtime)",
        "ru": "Deno (JavaScript-среда)",
        "zh": "Deno（JavaScript 运行时）",
    },
    "sites.need.deno.desc": {
        "en": "Helps yt-dlp pass YouTube's JavaScript challenges so more formats are available.",
        "ru": "Помогает yt-dlp проходить JavaScript-проверки YouTube, чтобы было доступно больше форматов.",
        "zh": "帮助 yt-dlp 通过 YouTube 的 JavaScript 校验，提供更多可用格式。",
    },
    "sites.cannot.drm.title": {
        "en": "DRM-protected streaming services",
        "ru": "DRM-сервисы по подписке",
        "zh": "受 DRM 保护的流媒体服务",
    },
    "sites.cannot.drm.desc": {
        "en": "Netflix, Spotify, Disney+, Prime Video, Apple Music/TV, HBO Max and similar. yt-dlp does not bypass DRM.",
        "ru": "Netflix, Spotify, Disney+, Prime Video, Apple Music/TV, HBO Max и подобные. yt-dlp не обходит DRM-защиту.",
        "zh": "Netflix、Spotify、Disney+、Prime Video、Apple Music/TV、HBO Max 等。yt-dlp 不会绕过 DRM。",
    },
    "sites.cannot.threads.title": {"en": "Threads", "ru": "Threads", "zh": "Threads"},
    "sites.cannot.threads.desc": {
        "en": "There is no yt-dlp extractor for Threads yet, so its videos cannot be downloaded.",
        "ru": "Экстрактора yt-dlp для Threads пока нет, поэтому видео оттуда скачать нельзя.",
        "zh": "yt-dlp 目前还没有 Threads 提取器，因此无法下载其中的视频。",
    },
    "sites.cannot.playlist.title": {
        "en": "Playlists and whole profiles",
        "ru": "Плейлисты и целые профили",
        "zh": "播放列表与整个主页",
    },
    "sites.cannot.playlist.desc": {
        "en": "The app downloads one video per link. Playlists and bulk profile downloads are not supported yet.",
        "ru": "Приложение скачивает один ролик по ссылке. Плейлисты и массовое скачивание профилей пока не поддерживаются.",
        "zh": "应用每次只下载链接中的一个视频。尚不支持播放列表和批量主页下载。",
    },
    "sites.cannot.private.title": {
        "en": "Private content without access",
        "ru": "Закрытый контент без доступа",
        "zh": "无权访问的私密内容",
    },
    "sites.cannot.private.desc": {
        "en": "Private accounts, stories and videos without permission or valid cookies cannot be downloaded.",
        "ru": "Закрытые аккаунты, сторис и видео без доступа и действующих cookies скачать нельзя.",
        "zh": "未经许可或没有有效 Cookies 的私密账号、快拍和视频无法下载。",
    },
    "sites.link.button": {
        "en": "Full list on GitHub",
        "ru": "Полный список на GitHub",
        "zh": "GitHub 上的完整列表",
    },
    "sites.link.hint": {
        "en": "Opens yt-dlp's supported sites page in your browser.",
        "ru": "Откроет страницу поддерживаемых сайтов yt-dlp в браузере.",
        "zh": "在浏览器中打开 yt-dlp 支持的网站页面。",
    },
    "sites.link.error": {
        "en": "Could not open the browser.",
        "ru": "Не удалось открыть браузер.",
        "zh": "无法打开浏览器。",
    },
}

_current_language = "en"


def resolve_language(preference: str | None) -> str:
    """Resolve a stored preference (or system locale) to en/ru/zh."""
    if preference in LANGUAGES:
        return preference  # type: ignore[return-value]
    env = (
        os.environ.get("LC_ALL")
        or os.environ.get("LC_MESSAGES")
        or os.environ.get("LANG")
        or ""
    ).lower()
    if env.startswith("ru"):
        return "ru"
    if env.startswith("zh"):
        return "zh"
    return "en"


def set_language(language: str) -> None:
    global _current_language
    _current_language = language if language in LANGUAGES else "en"


def get_language() -> str:
    return _current_language


def tr(key: str, **kwargs: Any) -> str:
    """Translate a key, falling back to English and then to the key itself."""
    entry = TRANSLATIONS.get(key)
    if entry is None:
        text = key
    else:
        text = entry.get(_current_language) or entry.get("en") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def language_label(choice: str) -> str:
    key = f"lang.{choice}" if choice in ("system", "en", "ru", "zh") else "lang.en"
    return tr(key)
