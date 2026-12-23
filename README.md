# TubeDrop

TubeDrop is a portable Windows app that saves a YouTube video or its audio to a folder you choose. The Midnight interface previews the video, shows available resolutions, and reports the download and conversion progress.

- **Download range** lets you save the full video or choose a start and end time after analyzing the link. Enter seconds, `MM:SS`, or `HH:MM:SS` (for example, `1:15` to `2:30`). You can save the selected range in any of the video or audio formats, and the saved filename includes the clip times.
- **Video formats** include MP4, MKV, WebM, and MOV.
- **Audio formats** include MP3, M4A, WAV, FLAC, and Opus. MP3 supports 128, 192, 256, and 320 kbps.
- **Local files** are saved without overwriting files of the same name. The app remembers your last folder in a Windows settings file.

Use TubeDrop with content you have permission to download.

## Build on Windows

Install 64-bit [Python 3.13](https://www.python.org/downloads/windows/) with Tcl/Tk. Then create a virtual environment from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==13.0.0 PyInstaller==6.21.0
New-Item -ItemType Directory -Force -Path .build/tools
```

Place these Windows x64 runtime files in `.build/tools`.

| Dependency | Files |
| --- | --- |
| [yt-dlp 2026.12.12](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12) | `yt-dlp.exe` and the [third-party notices](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/THIRD_PARTY_LICENSES.txt) |
| [Deno 2.9.9](https://github.com/denoland/deno/releases/tag/v2.9.9) | `deno.exe` from the Windows x64 ZIP and its license |
| [FFmpeg Windows shared build](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-12-16-13-58) | `ffmpeg.exe`, `ffprobe.exe`, and the DLLs from the `win64-gpl-shared` archive's `bin` folder, plus its license |

Give the license files distinct names, such as `Deno-LICENSE.txt` and `FFmpeg-LICENSE.txt`, so both are bundled.

Run from source with `.\.venv\Scripts\python.exe app.py`, or package the portable app.

```powershell
$assetPath = (Resolve-Path assets).Path
$toolPath = (Resolve-Path .build/tools).Path
$iconPath = Join-Path $assetPath tubedrop.ico
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --noupx `
  --name TubeDrop --icon $iconPath --exclude-module numpy `
  --add-data "$assetPath;assets" --add-data "$toolPath;tools" `
  --workpath .build/pyinstaller --specpath .build --distpath dist app.py
```

Double-click `dist/TubeDrop.exe` to run the resulting unsigned executable.

## Design files

The desktop app implements Midnight in `midnight.py`. The interactive design comparisons are in [ui-directions](ui-directions/index.html), and the earlier workflow prototype is in [ui-preview](ui-preview/index.html). Those prototypes simulate downloads.
