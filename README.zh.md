# yt-dlp GUI

[English](README.md) | [Русский](README.ru.md) | **中文**

一个轻量、原生的 **GTK4 / libadwaita** 图形界面，用于 [yt-dlp](https://github.com/yt-dlp/yt-dlp)。
粘贴链接、选择画质、指定文件夹，即可从 YouTube、VK、TikTok、Instagram 以及数千个其他网站下载视频或音频。

![yt-dlp GUI 主窗口](docs/screenshot.png)

界面采用柔和的单色卡片风格：淡紫灰色背景上的白色圆角卡片、深色主视觉面板和黑色胶囊按钮。

![License](https://img.shields.io/badge/license-MIT-black)
![Version](https://img.shields.io/badge/version-0.2.0-black)
![Python](https://img.shields.io/badge/python-3.10%2B-black)
![GTK](https://img.shields.io/badge/GTK-4-black)

## 功能

- **粘贴 → 解析 → 下载** 流程，带有从剪贴板粘贴的按钮。
- **真实的画质选择**：列表根据 yt-dlp 为链接返回的格式生成（例如 `1080p`、`720p`……以及仅音频 MP3）。
  竖屏 Reels 会显示为熟悉的画质数字（1080×1920 → `1080p`）。
- **元数据预览**：标题、作者、时长、来源和缩略图。
- **文件夹选择**：记住上次的下载目录。文件直接保存到所选文件夹中，不会再为每个频道或作者创建子文件夹。
- **浏览器 Cookies**：可读取 Chrome、Chromium、Firefox、Brave、Edge、Opera 和 Vivaldi 的 Cookies，
  因此需要登录的网站也能使用。也可以选择导出的 Netscape 格式 `cookies.txt` 文件——无需系统密钥环。
- **“支持的网站”窗口**：独立的参考窗口，按类别列出支持的服务、部分网站所需的条件
  （Cookies、ffmpeg、Deno）以及不支持的内容（DRM 服务、Threads、播放列表、无权访问的私密内容）。
- **自动更新的 yt-dlp**：从 GitHub 下载官方独立 Linux 可执行文件，使用 `SHA2-256SUMS`
  校验 SHA-256，并保存到 `~/.local/share/yt-dlp-gui/bin/yt-dlp`。无需 root、pip 或系统软件包；
  应用会优先使用这份副本，而不是系统中的 `yt-dlp`。
- **进度、速度、剩余时间和取消**，完成后显示通知并写入下载历史。
- **三种语言**：English、Русский、中文，可即时切换，并自动检测系统语言。
- **Cookie 容错**：遇到短暂的 keyring 错误会自动重试；如果密钥环一直不可用，会显示清晰的提示。
- **无遥测**、无后台常驻服务；除下载网站和更新 yt-dlp 所需的 GitHub 外，不会发起其他网络请求。

## 系统要求

- Linux（Wayland 或 X11 会话）
- Python 3.10+
- PyGObject、GTK 4.10+ 和 libadwaita 1.4+
- `ffmpeg`（可选：用于合并分离的视频/音频流以及提取 MP3）
- Deno 或其他 yt-dlp 支持的 JavaScript 运行时（可选，但建议安装以完整支持 YouTube——
  yt-dlp 需要用它来解决 YouTube 的 JavaScript 校验）

Arch Linux：

```bash
sudo pacman -S python-gobject gtk4 libadwaita ffmpeg deno
```

Debian / Ubuntu：

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg
# Deno: https://docs.deno.com/runtime/getting_started/installation/
```

Fedora：

```bash
sudo dnf install python3-gobject gtk4 libadwaita ffmpeg
# Deno: https://docs.deno.com/runtime/getting_started/installation/
```

不需要预先安装 `yt-dlp`：应用在首次启动时可以一键下载官方独立可执行文件，并持续更新它。

## 从源码运行

```bash
git clone https://github.com/etiennushka/yt-dlp-gui.git
cd yt-dlp-gui
chmod +x yt-dlp-gui
./yt-dlp-gui
```

或者

```bash
python3 -m ytdlp_gui
```

首次启动时，请打开右侧的 **“yt-dlp 引擎”** 卡片，然后点击 **“安装 yt-dlp”**（或 **“更新 yt-dlp”**）。

## 为当前用户安装

```bash
./scripts/install.sh
```

脚本会将应用复制到 `~/.local/share/yt-dlp-gui`，把启动器安装到 `~/.local/bin/yt-dlp-gui`，
并将 `.desktop` 文件、图标和 AppStream 元数据添加到 `~/.local/share`。
请确保 `~/.local/bin` 在 `PATH` 中。安装后可以在应用菜单中找到 **yt-dlp GUI**。

### 卸载

```bash
rm -rf ~/.local/share/yt-dlp-gui ~/.local/bin/yt-dlp-gui \
       ~/.local/share/applications/io.github.etiennushka.YtDlpGui.desktop \
       ~/.local/share/icons/hicolor/scalable/apps/io.github.etiennushka.YtDlpGui.svg \
       ~/.local/share/metainfo/io.github.etiennushka.YtDlpGui.metainfo.xml \
       ~/.config/yt-dlp-gui
```

已下载的视频以及 `~/.local/share/yt-dlp-gui` 中的 yt-dlp 可执行文件也会一并删除。

## 支持的网站

应用会把链接交给 yt-dlp，因此 yt-dlp 支持的所有网站都可以使用同一套界面。常见示例：

- **视频与社交网络**：YouTube、TikTok、Twitter/X、Facebook、Reddit、Vimeo、Twitch、
  Dailymotion、Rumble、PeerTube、Bilibili、微博、抖音
- **俄罗斯与独联体**：VK Video、Rutube
- **Instagram**：单个帖子和 Reels（需要浏览器 Cookies）
- **音频与播客**：SoundCloud、Bandcamp、Mixcloud、Archive.org、播客
- **直链与媒体网站**：MP4/WebM、M3U8/HLS、MP3 直链，以及通过通用提取器支持的数千个新闻和媒体页面

主窗口中的 **“支持的网站”** 卡片会打开一个独立窗口，其中按类别列出了支持的服务、使用条件和限制。

### 不支持的内容

- **受 DRM 保护的流媒体服务**：Netflix、Spotify、Disney+、Prime Video、Apple Music/TV、
  HBO Max 等——yt-dlp 不会绕过 DRM。
- **Threads**：yt-dlp 目前还没有对应的提取器。
- **播放列表和整个主页**：应用每次只下载链接中的一个视频；尚不支持播放列表和批量下载主页。
- **无权访问的私密内容**：私密账号、快拍和视频需要访问权限或有效的 Cookies。

## 需要登录的网站

Instagram 是一个典型例子：单个 Reels 和帖子配合 Chrome Cookies 即可使用。

1. 在 Chrome（或列表中的其他浏览器）中登录该网站。
2. 在 **设置 → 浏览器 Cookies** 中选择该浏览器（默认是 Chrome）。
3. 粘贴链接并点击 **“解析”**。

如果系统密钥环刚刚重启或被锁定，yt-dlp 可能无法读取 Cookies。应用会请求 GNOME Keyring
解锁并自动重试；如果密钥环仍然不可用，会显示清晰的提示。

如果 GNOME Keyring 在你的会话中反复被锁定或崩溃，请在 **“浏览器 Cookies”** 中选择
**“Cookies 文件（cookies.txt）”**，并指定从浏览器导出的 Netscape 格式 cookies 文件。
此模式完全不访问系统密钥环。

## yt-dlp 更新机制

**“yt-dlp 引擎”** 卡片会显示已安装版本和最新版本。点击 **“检查更新”** 或 **“更新 yt-dlp”**：

1. 通过 GitHub 重定向获取最新发布标签（不受 API 速率限制影响）。
2. 下载适合当前架构的独立文件（`yt-dlp_linux`、`yt-dlp_linux_aarch64` 或通用 `yt-dlp`）到临时文件。
3. 使用发布中的 `SHA2-256SUMS` 校验 SHA-256。
4. 将文件原子地移动到 `~/.local/share/yt-dlp-gui/bin/yt-dlp` 并赋予可执行权限。

## 故障排除

- **YouTube 只显示低画质或要求登录**：请安装 Deno，并确认已在 **“浏览器 Cookies”**
  所选的浏览器中登录 YouTube。yt-dlp 需要 JavaScript 运行时来解决 YouTube 的校验。
- **`failed to read from keyring`**：系统密钥环（GNOME Keyring / KWallet）被锁定或刚刚重启。
  请等待几秒、解锁密钥环，然后再次点击 **“解析”**；应用也会自动重试。如果反复出现，
  请在 **“浏览器 Cookies”** 中改用 `cookies.txt` 文件。
- **`Remote peer disconnected` / 下载中断**：与媒体服务器之间的网络波动。应用会自动重试下载两次；
  如果仍然失败，请检查网络连接后再次点击 **“下载”**。
- **网站要求登录**：在 **“浏览器 Cookies”** 中选择已登录的浏览器，然后再次点击 **“解析”**。
- **缺少工具**：安装 `ffmpeg` 以支持 MP3 和格式合并，安装 `deno` 以支持 YouTube。
  **“支持的网站”** 窗口中列出了各项功能所需的依赖。

## 项目结构

```
ytdlp_gui/
  app.py           Adw.Application 入口、CSS 和图标加载
  window.py        主 GTK4/libadwaita 窗口与界面逻辑
  sites_window.py  “支持的网站”参考窗口
  backend.py       查找/更新 yt-dlp、元数据、下载命令、输出解析
  config.py        设置、历史记录、XDG 路径
  i18n.py          英语 / 俄语 / 中文翻译
  style.css        柔和的单色卡片主题
data/              .desktop 文件、AppStream 元数据、图标
docs/              README 使用的截图
scripts/           install.sh
tests/             核心逻辑单元测试
```

运行测试：

```bash
python3 -m unittest discover -s tests -v
```

## 翻译

所有界面字符串都位于 `ytdlp_gui/i18n.py` 的字典中。要添加新语言，请在
`LANGUAGES` / `LANGUAGE_CHOICES` 中添加语言代码，并为每个键提供翻译
（测试会检查是否有遗漏的键）。

## 参与贡献

欢迎提交 Issue 和 Pull Request。请保持与 `style.css` 一致的界面风格，运行测试，
并确认 `test_every_key_has_all_languages` 对三种语言都通过。

## 许可证

[MIT](LICENSE) © 2026 etiennushka.

本项目与 yt-dlp、Google、Meta 或其可下载内容的任何网站均无关联。
请遵守版权和网站服务条款，仅下载你有权保存的内容。
