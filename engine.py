"""Inspect a YouTube link and save the selected media on Windows."""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit


VIDEO_FORMATS = ("MP4", "MKV", "WebM", "MOV")
AUDIO_FORMATS = ("MP3", "M4A", "WAV", "FLAC", "Opus")
MP3_RATES = (128, 192, 256, 320)
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
BROWSERS = ("firefox", "chrome", "edge", "brave", "opera", "vivaldi")
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
TOOLS = RESOURCES / "tools" if getattr(sys, "frozen", False) else RESOURCES / ".build" / "tools"


class DownloadError(Exception):
    pass


class Cancelled(Exception):
    pass


@dataclass(frozen=True)
class YouTubeSession:
    browser: str | None = None
    cookie_file: Path | None = None

    def __post_init__(self):
        if self.browser is not None and (self.browser not in BROWSERS or self.cookie_file is not None):
            raise ValueError("Choose one supported browser or a cookies file.")

    @property
    def label(self):
        if self.browser:
            return self.browser.capitalize()
        if self.cookie_file:
            return "Cookies file"
        return "Public access"


def authentication_error(message):
    detail = message.casefold().replace("’", "'")
    if any(term in detail for term in ("sign in to confirm", "sign in to", "login required",
                                        "log in to", "authentication required", "confirm your age")):
        return "YouTube requires sign-in"
    if any(term in detail for term in ("could not copy", "cookie database", "failed to decrypt", "dpapi",
                                        "cookies file", "netscape format", "cookies.txt")):
        return "Session unavailable"
    return None


@contextmanager
def session_options(session):
    if session is None:
        yield []
    elif session.browser:
        yield ["--cookies-from-browser", session.browser]
    elif session.cookie_file:
        # yt-dlp writes cookie changes back to its input. Keep the selected
        # file intact and remove our temporary copy after each operation.
        with TemporaryDirectory(prefix="TubeDrop-session-") as temporary:
            copy = Path(temporary) / "cookies.txt"
            try:
                shutil.copyfile(session.cookie_file, copy)
            except OSError as error:
                raise DownloadError("Could not read the selected cookies file. Choose it again.") from error
            yield ["--cookies", copy]
    else:
        yield []


def youtube_url(value):
    value = value.strip()
    try:
        parsed = urlsplit(value if "://" in value else "https://" + value)
        host = parsed.hostname
        parts = parsed.path.strip("/").split("/")
        if parsed.scheme in {"https", "http"} and not parsed.username and not parsed.password:
            if host == "youtu.be" and len(parts) == 1:
                identifier = parts[0]
            elif host in YOUTUBE_HOSTS and parts == ["watch"]:
                identifier = parse_qs(parsed.query).get("v", [""])[0]
            elif host in YOUTUBE_HOSTS and len(parts) == 2 and parts[0] in {"shorts", "live", "embed"}:
                identifier = parts[1]
            else:
                identifier = ""
            if VIDEO_ID.fullmatch(identifier):
                return f"https://www.youtube.com/watch?v={identifier}"
    except ValueError:
        pass
    raise DownloadError("Paste a link to an individual YouTube video or Short.")


class Operation:
    def __init__(self):
        self.cancelled = threading.Event()
        self.lock = threading.Lock()
        self.child = None

    def check(self):
        if self.cancelled.is_set():
            raise Cancelled()

    def cancel(self):
        self.cancelled.set()
        with self.lock:
            child = self.child
        if child is not None and child.poll() is None:
            taskkill = Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"
            try:
                subprocess.run(
                    [str(taskkill), "/PID", str(child.pid), "/T", "/F"],
                    capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
                    timeout=8, check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
            if child.poll() is None:
                try:
                    child.kill()
                except OSError:
                    pass

    def run(self, arguments, on_line=lambda line: None):
        environment = os.environ.copy()
        environment["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        with self.lock:
            self.check()
            try:
                child = subprocess.Popen(
                    [str(argument) for argument in arguments], env=environment,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            except OSError as error:
                raise DownloadError(f"Could not start {Path(arguments[0]).name}. {error}") from error
            self.child = child
        output = deque(maxlen=14)
        try:
            with child.stdout:
                for raw in child.stdout:
                    line = raw.strip()
                    if line:
                        output.append(line)
                        on_line(line)
            return_code = child.wait()
            self.check()
            if return_code:
                errors = [line for line in output if line.startswith("ERROR:")]
                message = "\n".join(errors[-2:] or list(output)[-4:])
                raise DownloadError(message or f"{Path(arguments[0]).name} exited with code {return_code}.")
            return list(output)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            with self.lock:
                self.child = None


def yt_dlp_options():
    return [
        TOOLS / "yt-dlp.exe", "--ignore-config", "--no-plugin-dirs", "--no-playlist",
        "--no-colors", "--encoding", "utf-8", "--socket-timeout", "20",
        "--retries", "3", "--extractor-retries", "2", "--fragment-retries", "3",
        "--ffmpeg-location", TOOLS, "--no-js-runtimes", "--js-runtimes", f"deno:{TOOLS / 'deno.exe'}",
    ]


def inspect(operation, url, session=None):
    with session_options(session) as authentication:
        output = operation.run([*yt_dlp_options(), *authentication, "--dump-single-json", "--skip-download", "--", url])
    for line in reversed(output):
        if line.startswith("{"):
            info = json.loads(line)
            if info.get("live_status") in {"is_live", "is_upcoming", "post_live"}:
                raise DownloadError("Try again when the finished video is available on YouTube.")
            return info
    raise DownloadError("YouTube returned no video information.")


def has_stream(media_format, stream):
    return media_format.get(f"{stream}codec") not in (None, "", "none")


def resolution(media_format):
    height = media_format.get("height")
    width = media_format.get("width")
    if not isinstance(height, int) or height <= 0:
        return None
    return min(width, height) if isinstance(width, int) and width > 0 else height


def resolutions(info):
    return sorted({
        resolution(item) for item in info.get("formats", [])
        if has_stream(item, "v") and resolution(item) is not None
    }, reverse=True)


def can_copy_video(codec, container):
    if container == "mkv":
        return True
    if container == "webm":
        return codec.startswith(("vp8", "vp9", "vp09", "av1", "av01"))
    return codec.startswith(("avc1", "avc3", "h264"))


def can_copy_audio(codec, container):
    if container == "mkv":
        return True
    if container in {"webm", "opus"}:
        return codec.startswith("opus") or (container == "webm" and codec == "vorbis")
    return container in {"mp4", "mov", "m4a"} and codec.startswith(("mp4a", "aac"))


def select_streams(info, container, size=None):
    formats = info.get("formats", [])
    audio = [item for item in formats if has_stream(item, "a") and not has_stream(item, "v")]
    if size is None and not audio:
        audio = [item for item in formats if has_stream(item, "a")]

    def best_audio(candidates):
        return max(reversed(candidates), key=lambda item: (
            item.get("language_preference") or 0,
            can_copy_audio(item["acodec"], container),
            item.get("protocol") in {"http", "https"},
        ), default=None)

    if size is None:
        selected = best_audio(audio)
        if selected is None:
            raise DownloadError("There is no downloadable audio stream for this video.")
        return [selected]

    video = [item for item in formats if has_stream(item, "v") and resolution(item) == size]
    if not video:
        raise DownloadError("This resolution is no longer available. Analyze the link again.")
    selected = max(reversed(video), key=lambda item: (
        bool(audio) or has_stream(item, "a"),
        can_copy_video(item["vcodec"], container),
        item.get("protocol") in {"http", "https"},
    ))
    if has_stream(selected, "a"):
        return [selected]
    selected_audio = best_audio(audio)
    return [selected, selected_audio] if selected_audio is not None else [selected]


def estimate_download(streams):
    sizes = [item.get("filesize") or item.get("filesize_approx") for item in streams]
    return sum(sizes) if all(sizes) else None


def known_duration(info):
    duration = info.get("duration")
    return duration if isinstance(duration, (int, float)) and math.isfinite(duration) and duration > 0 else None


def parse_timestamp(value):
    parts = value.strip().split(":")
    if (not 1 <= len(parts) <= 3
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,3})?", parts[-1])
            or any(not re.fullmatch(r"[0-9]+", part) for part in parts[:-1])):
        raise DownloadError("Enter seconds, MM:SS or HH:MM:SS (e.g. 1:30).")
    try:
        seconds = float(parts[-1])
        if len(parts) > 1 and seconds >= 60:
            raise ValueError
        if len(parts) == 3 and int(parts[1]) >= 60:
            raise ValueError
        total = seconds + sum(int(part) * 60 ** index for index, part in enumerate(reversed(parts[:-1]), 1))
        if not math.isfinite(total):
            raise ValueError
        return total
    except (ValueError, OverflowError):
        raise DownloadError("Enter a valid timestamp (e.g. 1:30 or 1:02:30).") from None


def format_timestamp(seconds):
    milliseconds = math.floor(seconds * 1000 + 0.000001)
    whole, fraction = divmod(milliseconds, 1000)
    hours, remainder = divmod(whole, 3600)
    minutes, seconds = divmod(remainder, 60)
    text = f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"
    return text + (f".{fraction:03}".rstrip("0") if fraction else "")


def validate_time_range(time_range, duration):
    start, end = time_range
    if duration is None:
        raise DownloadError("The video duration is unavailable for a time range.")
    if not all(math.isfinite(value) for value in (start, end)) or start < 0 or end <= start:
        raise DownloadError("The end time must be after the start time.")
    if end > duration:
        raise DownloadError(f"The end time must be within {format_timestamp(duration)}.")
    return start, end


def filename_stem(title, identifier):
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)
    title = title.strip(" .")[:85].rstrip(" .") or "YouTube video"
    if re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])", title.split(".")[0], re.I):
        title = "_" + title
    return f"{title} [{identifier}]"


def save_without_overwriting(source, folder, stem):
    for number in range(1, 10000):
        suffix = f" ({number})" if number > 1 else ""
        destination = folder / f"{stem}{suffix}{source.suffix}"
        try:
            source.rename(destination)
            return destination
        except FileExistsError:
            continue
    raise DownloadError("Too many files share this name. Choose another folder.")


def conversion_options(streams, container, is_video, rate):
    video_codec = next((item["vcodec"] for item in streams if has_stream(item, "v")), "")
    audio_codec = next((item["acodec"] for item in streams if has_stream(item, "a")), "")
    options = ["-map", "0:v:0", "-map", "0:a:0?"] if is_video else ["-map", "0:a:0", "-vn"]
    if is_video:
        if can_copy_video(video_codec, container):
            options += ["-c:v", "copy"]
        elif container == "webm":
            options += ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-deadline", "good", "-cpu-used", "4"]
        else:
            options += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]
    if can_copy_audio(audio_codec, container):
        options += ["-c:a", "copy"]
    elif container == "mp3":
        options += ["-c:a", "libmp3lame", "-ac", "2", "-b:a", f"{rate}k"]
    elif container in {"webm", "opus"}:
        options += ["-c:a", "libopus", "-ac", "2", "-b:a", "160k"]
    elif container == "wav":
        options += ["-c:a", "pcm_s16le"]
    elif container == "flac":
        options += ["-c:a", "flac"]
    else:
        options += ["-c:a", "aac", "-b:a", "192k"]
    if container in {"mp4", "m4a", "mov"}:
        options += ["-movflags", "+faststart"]
    return options


def probe_streams(operation, media_file):
    # The section downloader may re-encode streams, so use their actual
    # codecs when deciding whether the final format can copy them.
    lines = []
    operation.run([
        TOOLS / "ffprobe.exe", "-v", "error", "-show_entries", "stream=codec_type,codec_name",
        "-of", "json", media_file,
    ], lines.append)
    return [
        {"vcodec": stream["codec_name"]} if stream["codec_type"] == "video" else {"acodec": stream["codec_name"]}
        for stream in json.loads("\n".join(lines))["streams"]
        if stream.get("codec_type") in {"video", "audio"} and stream.get("codec_name")
    ]


def download(operation, url, info, folder, container, size, rate, progress, time_range=None, session=None):
    if not folder.is_dir():
        raise DownloadError("Choose an existing destination folder.")
    if container not in {item.lower() for item in (*VIDEO_FORMATS, *AUDIO_FORMATS)}:
        raise DownloadError("Choose an output format.")
    streams = select_streams(info, container, size)
    format_ids = "+".join(item["format_id"] for item in streams)
    duration = known_duration(info)
    section_options = []
    if time_range is not None:
        start, end = validate_time_range(time_range, duration)
        duration = end - start
        section_options = [
            "--download-sections", f"*{start:.3f}-{end:.3f}", "--force-keyframes-at-cuts",
            "--downloader-args", "ffmpeg_o:-loglevel error -nostats -progress pipe:1",
        ]

    with TemporaryDirectory(prefix="TubeDrop-", dir=folder) as temporary:
        workspace = Path(temporary)
        media_file = None

        def download_line(line):
            nonlocal media_file
            if line.startswith("TUBEDROP-FILE:"):
                media_file = Path(json.loads(line.partition(":")[2]))
            elif line.startswith("TUBEDROP-DOWNLOAD:"):
                value, speed, eta = (item.strip() for item in line.partition(":")[2].split("|", 2))
                if value.endswith("%"):
                    detail = "  ·  ".join(item for item in (value, speed if speed != "Unknown" else "",
                                                           f"{eta} left" if eta not in {"Unknown", "00:00"} else "") if item)
                    progress("Downloading", detail, float(value[:-1]))
            elif line.startswith("[Merger]"):
                progress("Combining video and audio", "FFmpeg is joining the streams.", None)
            elif time_range is not None and line.startswith("out_time_us="):
                value = line.partition("=")[2]
                if value.lstrip("-").isdigit():
                    percent = max(0, min(99.5, int(value) / (duration * 10000)))
                    progress("Downloading clip", f"{percent:.0f}% of selected range", percent)

        if time_range is not None:
            progress("Downloading clip", f"{format_timestamp(start)} – {format_timestamp(end)}", None)
        with session_options(session) as authentication:
            operation.run([
                *yt_dlp_options(), *authentication, "--newline", "--progress", "--progress-delta", "0.25",
                "--progress-template",
                "download:TUBEDROP-DOWNLOAD:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s",
                "--print", "after_move:TUBEDROP-FILE:%(filepath)j", "--no-simulate",
                "--no-mtime", "--merge-output-format", "mkv", "--format", format_ids,
                *section_options,
                "--output", workspace / "source.%(ext)s", "--", url,
            ], download_line)
        if media_file is None or media_file.parent != workspace or not media_file.is_file():
            raise DownloadError("The download engine did not return a media file.")

        progress("Preparing " + container.upper(), "FFmpeg is preparing your selected format.", None)
        result = workspace / f"output.{container}"
        if time_range is not None:
            streams = probe_streams(operation, media_file)

        def conversion_line(line):
            if line.startswith("out_time_us=") and duration:
                value = line.partition("=")[2]
                if value.lstrip("-").isdigit():
                    percent = max(0, min(99.5, int(value) / (duration * 10000)))
                    progress("Preparing " + container.upper(), f"{percent:.0f}% converted", percent)

        operation.run([
            TOOLS / "ffmpeg.exe", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-nostats", "-progress", "pipe:1", "-i", media_file,
            *conversion_options(streams, container, size is not None, rate), result,
        ], conversion_line)
        operation.check()
        if not result.is_file() or result.stat().st_size == 0:
            raise DownloadError("FFmpeg did not produce a media file.")
        stem = filename_stem(info.get("title") or "YouTube video", info["id"])
        if time_range is not None:
            start_text = format_timestamp(start).replace(":", "-")
            end_text = format_timestamp(end).replace(":", "-")
            stem += f" [clip {start_text} to {end_text}]"
        return save_without_overwriting(result, folder, stem)
