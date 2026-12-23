# TubeDrop

TubeDrop is a portable Windows app that saves a YouTube video or its audio to a folder you choose. The Studio Slate interface previews the video, shows source streams and output settings, and reports the download and conversion progress.

- **Download range** lets you save the full video or choose a start and end time after analyzing the link. Enter seconds, `MM:SS`, or `HH:MM:SS` (for example, `1:15` to `2:30`), or drag the handles on the time-range ruler. You can save the selected range in any of the video or audio formats, and the saved filename includes the clip times.
- **Video formats** include MP4, MKV, WebM, and MOV.
- **Audio formats** include MP3, M4A, WAV, FLAC, and Opus. MP3 supports 128, 192, 256, and 320 kbps.
- **Local files** are saved without overwriting files of the same name. The app remembers your last folder in a Windows settings file.

Use TubeDrop with content you have permission to download.

## If YouTube asks you to sign in

YouTube sometimes requires a signed-in session before it provides video details. TubeDrop starts with public access.

1. Open the video on YouTube in your preferred browser and sign in, if required.
2. In TubeDrop, open **Sign-in options** and choose the browser containing that session. Select **Use connection** to retry analysis.
3. If Chrome, Edge, Brave, or another Chromium browser locks its cookie database, close it completely before retrying. Windows may also restrict access to its encrypted cookies. In that case, use a signed-in Firefox session or choose an exported YouTube `cookies.txt` file.

The selected session is used for both analysis and downloads. It remains selected until you exit TubeDrop or change the connection method. A cookies file is used from a temporary local copy, so the original stays intact. YouTube can still reject an expired or restricted account session. See the [yt-dlp cookie instructions](https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp) and [YouTube cookie guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies).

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

Studio Slate uses the desktop layout in `app.py` and theme in `midnight.py`. The earlier design comparisons in [ui-directions](ui-directions/index.html) and workflow prototype in [ui-preview](ui-preview/index.html) simulate downloads. Current design tokens are recorded in [DESIGN.md](DESIGN.md).
