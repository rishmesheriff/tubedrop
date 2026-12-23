# <img src="assets/brand/tubedrop-logo.png" alt="TubeDrop logo" width="42" height="42" valign="middle"> TubeDrop

[![TubeDrop – Save the whole video or just the clip, with an example custom time range](assets/brand/tubedrop-banner.png)](https://github.com/rishmesheriff/tubedrop/releases/latest)

TubeDrop is a portable Windows app for downloading YouTube videos and audio. Paste a link, preview the video, choose a format and time range, and save the result to your PC.

[**Download TubeDrop v1.0.0 for Windows (64-bit)**](https://github.com/rishmesheriff/tubedrop/releases/download/v1.0.0/TubeDrop.exe) · [Release notes and source](https://github.com/rishmesheriff/tubedrop/releases/tag/v1.0.0)

![TubeDrop v1.0.0 showing the video preview, clip start and end times, format and download controls](docs/screenshots/tubedrop-v1.png)

*The v1.0.0 Midnight interface with a sample video and selected time range.*

## Features

- **Full video or a custom clip.** Choose the start and end time in seconds, `MM:SS`, or `HH:MM:SS`. Clip filenames include the selected timestamps.
- **Video formats** include MP4, MKV, WebM, and MOV.
- **Audio formats** include MP3, M4A, WAV, FLAC, and Opus. MP3 supports 128, 192, 256, and 320 kbps.
- **Download settings at a glance.** Preview the source video, choose an available resolution, see the estimated download size, and follow progress.
- **Save where you want.** The app keeps existing files with the same name and remembers your last folder.

## Quick start

1. Download `TubeDrop.exe` from [Releases](https://github.com/rishmesheriff/tubedrop/releases/tag/v1.0.0) and run it.
2. Paste a link to a YouTube video or Short and select **Analyze**.
3. Choose **Video** or **Audio**, the format and quality, and **Full video** or **Time range**.
4. Select a destination folder and start the download.

The v1.0.0 executable bundles its media tools and uses public YouTube access. YouTube can require sign-in for some requests. The development version on `main` includes optional sign-in recovery.

Use TubeDrop with content you have permission to download.

## Development version

The default branch contains the newer Studio Slate interface, a draggable time-range ruler, detailed source-stream information, and optional browser-session recovery. To build the exact released version, use [the v1.0.0 source tag](https://github.com/rishmesheriff/tubedrop/tree/v1.0.0).

### If YouTube asks you to sign in (development build)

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
