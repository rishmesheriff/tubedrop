import io
import json
import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tempfile import NamedTemporaryFile
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageOps, ImageTk

import engine
from midnight import (
    ACCENT, BACKGROUND, BEZEL, FONT, INK, LABEL_FONT, MUTED, PANEL, RED, SUCCESS,
    configure_theme, set_caption,
)


SETTINGS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TubeDrop" / "settings.json"


def initial_folder():
    try:
        saved = Path(json.loads(SETTINGS.read_text(encoding="utf-8"))["folder"])
        if saved.is_absolute() and saved.is_dir():
            return str(saved)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    downloads = Path.home() / "Downloads"
    return str(downloads if downloads.is_dir() else Path.home())


def remember_folder(folder):
    temporary = None
    try:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=SETTINGS.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump({"folder": str(folder)}, file)
        temporary.replace(SETTINGS)
    except OSError:
        pass
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def duration_text(seconds):
    if not seconds:
        return ""
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


class TubeDrop:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.operation = None
        self.info = None
        self.analyzed_url = None
        self.saved_file = None
        self.thumbnail_image = None
        self.thumbnail_source = None
        self.thumbnail_resize = None
        self.preview_duration = ""
        self.closing = False
        self.url = tk.StringVar()
        self.folder = tk.StringVar(value=initial_folder())
        self.mode = tk.StringVar(value="Video")
        self.range_mode = tk.StringVar(value="Full video")
        self.start_time = tk.StringVar(value="0:00")
        self.end_time = tk.StringVar()
        self.output = tk.StringVar(value="MP4")
        self.quality = tk.StringVar()
        self.quality_label = tk.StringVar(value="Resolution")
        self.size_label = tk.StringVar(value="—")
        self.download_label = tk.StringVar(value="Download MP4   ↓")
        self.url.trace_add("write", self.link_changed)
        self.root.title("TubeDrop")
        width = min(1100, self.root.winfo_screenwidth() - 48)
        height = min(730, self.root.winfo_screenheight() - 95)
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(min(740, width), min(630, height))
        self.root.configure(background=BACKGROUND)
        icon = engine.RESOURCES / "assets" / "tubedrop.ico"
        if icon.is_file():
            self.root.iconbitmap(default=str(icon))
        configure_theme(self.root)
        self.build()
        self.start_time.trace_add("write", self.range_changed)
        self.end_time.trace_add("write", self.range_changed)
        self.refresh_controls()
        self.root.bind("<Map>", self.on_window_mapped, add="+")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(65, self.check_events)

    def on_window_mapped(self, event):
        if event.widget is self.root:
            self.root.after_idle(lambda: set_caption(self.root))

    def label(self, parent, text="", *, background=BACKGROUND, color=INK, font=FONT, **options):
        return tk.Label(parent, text=text, bg=background, fg=color, font=font,
                        anchor="w", justify="left", **options)

    def build(self):
        main = tk.Frame(self.root, bg=BACKGROUND)
        main.pack(fill="both", expand=True, padx=30, pady=(22, 18))
        self.label(main, "Download a video", font=("Segoe UI Semibold", 29)).pack(anchor="w")
        self.label(main, "Save a full video or a clip to a folder on your PC.", color=MUTED).pack(
            anchor="w", pady=(1, 15))

        source = tk.Frame(main, bg=BACKGROUND)
        source.pack(fill="x", pady=(0, 17))
        source.columnconfigure(0, weight=1)
        self.label(source, "YouTube link", font=LABEL_FONT).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.link_entry = ttk.Entry(source, textvariable=self.url)
        self.link_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self.link_entry.bind("<Return>", lambda _event: self.analyze())
        self.analyze_button = ttk.Button(source, text="Analyze", command=self.analyze)
        self.analyze_button.grid(row=1, column=1, sticky="nsew")

        content = tk.Frame(main, bg=BACKGROUND)
        content.columnconfigure(0, weight=6, minsize=280, uniform="body")
        content.columnconfigure(1, weight=5, minsize=320, uniform="body")
        content.rowconfigure(0, weight=1)
        self.build_preview(content)
        self.build_options(content)
        self.build_status(main)
        content.pack(fill="both", expand=True)
        self.link_entry.focus_set()

    def build_preview(self, parent):
        preview = tk.Frame(parent, bg=PANEL, highlightbackground=BEZEL, highlightthickness=2)
        preview.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(0, weight=1)
        self.preview_image = tk.Canvas(preview, width=260, height=150, bg=PANEL, highlightthickness=0)
        self.preview_image.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 0))
        self.preview_image.bind("<Configure>", self.schedule_thumbnail)

        caption = tk.Frame(preview, bg=PANEL)
        caption.grid(row=1, column=0, sticky="ew", padx=13, pady=(10, 12))
        caption.columnconfigure(0, weight=1)
        self.preview_title = self.label(caption, "Video preview", background=PANEL,
                                        font=("Segoe UI Semibold", 15), wraplength=270)
        self.preview_title.grid(row=0, column=0, sticky="w")
        self.preview_detail = self.label(caption, "Analyze a YouTube link to see its details.",
                                         background=PANEL, color=MUTED, wraplength=270)
        self.preview_detail.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.source_label = self.label(caption, "Source resolution", background=PANEL, color=MUTED,
                                       font=("Segoe UI", 9))
        self.source_resolution = self.label(caption, background=PANEL, color=ACCENT, font=LABEL_FONT)
        self.source_label.grid(row=0, column=1, sticky="se", padx=(10, 0))
        self.source_resolution.grid(row=1, column=1, sticky="ne")
        self.source_label.grid_remove()
        self.source_resolution.grid_remove()
        caption.bind("<Configure>", self.resize_preview_caption)

        ranges = tk.Frame(preview, bg=PANEL)
        ranges.grid(row=2, column=0, sticky="ew", padx=13, pady=(0, 12))
        ranges.columnconfigure((0, 1), weight=1, uniform="range")
        self.label(ranges, "Download range", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))
        self.range_buttons = []
        for column, value in enumerate(("Full video", "Time range")):
            button = ttk.Radiobutton(ranges, text=value, variable=self.range_mode, value=value,
                                     style="Mode.TRadiobutton", command=self.range_changed)
            button.grid(row=1, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            self.range_buttons.append(button)

        self.time_fields = tk.Frame(ranges, bg=PANEL)
        self.time_fields.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.time_fields.columnconfigure((0, 1), weight=1, uniform="time")
        self.label(self.time_fields, "Start time", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self.label(self.time_fields, "End time", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 4))
        self.start_entry = ttk.Entry(self.time_fields, textvariable=self.start_time, width=12)
        self.start_entry.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        self.end_entry = ttk.Entry(self.time_fields, textvariable=self.end_time, width=12)
        self.end_entry.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        self.range_detail = self.label(ranges, background=PANEL, color=MUTED, font=("Segoe UI", 9),
                                       wraplength=240)
        self.range_detail.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        ranges.bind("<Configure>", lambda event: self.range_detail.configure(wraplength=event.width))

    def build_options(self, parent):
        form = tk.Frame(parent, bg=BACKGROUND)
        form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(0, weight=1)
        form.rowconfigure(7, weight=1)
        self.label(form, "Save as", font=LABEL_FONT).grid(row=0, column=0, sticky="w", pady=(0, 5))
        modes = tk.Frame(form, bg=BACKGROUND)
        modes.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        modes.columnconfigure((0, 1), weight=1, uniform="mode")
        self.mode_buttons = []
        for column, mode in enumerate(("Video", "Audio")):
            button = ttk.Radiobutton(modes, text=mode, variable=self.mode, value=mode,
                                     style="Mode.TRadiobutton", command=self.mode_changed)
            button.grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            self.mode_buttons.append(button)

        choices = tk.Frame(form, bg=BACKGROUND)
        choices.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        choices.columnconfigure((0, 1), weight=1, uniform="choices")
        self.label(choices, "Format", font=LABEL_FONT).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.label(choices, textvariable=self.quality_label, font=LABEL_FONT).grid(
            row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 5))
        self.format_combo = ttk.Combobox(choices, textvariable=self.output, values=engine.VIDEO_FORMATS,
                                         state="readonly", width=12)
        self.format_combo.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        self.format_combo.bind("<<ComboboxSelected>>", self.format_changed)
        self.quality_combo = ttk.Combobox(choices, textvariable=self.quality, state="disabled", width=12)
        self.quality_combo.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        self.quality_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_estimate())

        self.label(form, "Save to", font=LABEL_FONT).grid(row=3, column=0, sticky="w", pady=(0, 5))
        destination = tk.Frame(form, bg=BACKGROUND)
        destination.grid(row=4, column=0, sticky="ew")
        destination.columnconfigure(0, weight=1)
        self.folder_entry = ttk.Entry(destination, textvariable=self.folder)
        self.folder_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.browse_button = ttk.Button(destination, text="Browse…", command=self.browse)
        self.browse_button.grid(row=0, column=1, sticky="nsew")

        actions = tk.Frame(form, bg=BACKGROUND)
        actions.grid(row=8, column=0, sticky="ew", pady=(15, 0))
        actions.columnconfigure(0, weight=1)
        self.label(actions, "Estimated download", color=MUTED, font=("Segoe UI", 9)).grid(
            row=0, column=0, sticky="sw")
        self.label(actions, textvariable=self.size_label, font=("Segoe UI Semibold", 13)).grid(
            row=1, column=0, sticky="nw")
        self.download_button = ttk.Button(actions, textvariable=self.download_label,
                                          command=self.start_download, style="Primary.TButton")
        self.download_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(8, 0))
        self.download_button.state(["disabled"])

    def build_status(self, parent):
        footer = tk.Frame(parent, bg=BACKGROUND)
        footer.pack(side="bottom", fill="x", pady=(14, 0))
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
        tk.Frame(footer, height=1, bg=BEZEL).grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 7))
        self.status_title = self.label(footer, "Ready", font=LABEL_FONT)
        self.status_title.grid(row=1, column=0, sticky="w")
        self.cancel_button = ttk.Button(footer, text="Cancel", command=self.cancel)
        self.open_button = ttk.Button(footer, text="Open file", command=self.open_file)
        self.folder_button = ttk.Button(footer, text="Open folder", command=self.open_folder)
        self.status_detail = self.label(footer, "Analyze a link to get started.", color=MUTED,
                                        font=("Segoe UI", 9), wraplength=570)
        self.status_detail.grid(row=2, column=0, columnspan=2, sticky="w")
        footer.bind("<Configure>", lambda event: self.status_detail.configure(wraplength=max(240, event.width - 222)))
        self.progress = ttk.Progressbar(footer, mode="determinate")
        self.progress.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(5, 0))

    def resize_preview_caption(self, event=None):
        caption = self.preview_title.master
        width = event.width if event else caption.winfo_width()
        reserved = self.source_label.winfo_reqwidth() + 16 if self.source_label.winfo_manager() else 4
        for label in (self.preview_title, self.preview_detail):
            label.configure(wraplength=max(120, width - reserved))

    def schedule_thumbnail(self, _event=None):
        if self.thumbnail_resize:
            self.root.after_cancel(self.thumbnail_resize)
        self.thumbnail_resize = self.root.after(50, self.draw_thumbnail)

    def draw_thumbnail(self):
        self.thumbnail_resize = None
        canvas = self.preview_image
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if min(width, height) < 4:
            return
        if self.thumbnail_source is None:
            gradient = Image.radial_gradient("L").resize((width, height), Image.Resampling.BILINEAR)
            image = ImageOps.colorize(gradient, "#34305b", "#18192f")
        else:
            image = ImageOps.fit(self.thumbnail_source, (width, height), Image.Resampling.LANCZOS,
                                 centering=(0.5, 0.44))
        mask = Image.new("L", (width, height))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=12, fill=255)
        image.putalpha(mask)
        self.thumbnail_image = ImageTk.PhotoImage(image, master=self.root)
        canvas.delete("all")
        canvas.create_image(0, 0, image=self.thumbnail_image, anchor="nw")
        if self.thumbnail_source is None:
            x, y = width // 2, height // 2
            canvas.create_rectangle(x - 25, y - 18, x + 25, y + 18, outline="#b99dec", width=2)
            canvas.create_polygon(x - 5, y - 9, x - 5, y + 9, x + 10, y, fill=ACCENT, outline="")
        if self.preview_duration:
            stamp = canvas.create_text(width - 12, height - 11, text=self.preview_duration,
                                       fill=INK, font=("Segoe UI Semibold", 9), anchor="se")
            left, top, right, bottom = canvas.bbox(stamp)
            background = canvas.create_rectangle(left - 4, top - 2, right + 4, bottom + 2,
                                                 fill="#151629", outline="")
            canvas.tag_lower(background, stamp)

    def link_changed(self, *_):
        if self.info is not None:
            self.clear_preview()
            self.refresh_controls()

    def clear_preview(self):
        self.info = self.analyzed_url = None
        self.range_mode.set("Full video")
        self.start_time.set("0:00")
        self.end_time.set("")
        self.thumbnail_source = None
        self.preview_duration = ""
        self.preview_title.configure(text="Video preview")
        self.preview_detail.configure(text="Analyze a YouTube link to see its details.")
        self.source_label.grid_remove()
        self.source_resolution.grid_remove()
        self.resize_preview_caption()
        self.schedule_thumbnail()
        self.refresh_quality()

    def mode_changed(self):
        audio = self.mode.get() == "Audio"
        self.format_combo.configure(values=engine.AUDIO_FORMATS if audio else engine.VIDEO_FORMATS)
        self.output.set("MP3" if audio else "MP4")
        self.refresh_quality()
        self.refresh_controls()

    def format_changed(self, _event):
        self.refresh_quality()

    def refresh_quality(self):
        current = self.quality.get()
        video = self.mode.get() == "Video"
        if video:
            values = [f"{size}p" for size in engine.resolutions(self.info or {})]
            default = next((value for value in values if int(value[:-1]) <= 1080), values[0] if values else "")
            self.quality_label.set("Resolution")
        elif self.output.get() == "MP3":
            values = [f"{rate} kbps" for rate in engine.MP3_RATES]
            default = "192 kbps"
            self.quality_label.set("MP3 bitrate")
        else:
            values, default = [], "Automatic"
            self.quality_label.set("Quality")
        self.quality_combo.configure(values=values, state="readonly" if values and not self.operation else "disabled")
        self.quality.set(current if current in values else default)
        self.update_estimate()

    def selected_resolution(self):
        return int(self.quality.get()[:-1]) if self.mode.get() == "Video" else None

    def selected_time_range(self):
        if self.range_mode.get() == "Full video":
            return None
        start = engine.parse_timestamp(self.start_time.get())
        end = engine.parse_timestamp(self.end_time.get())
        return engine.validate_time_range((start, end), engine.known_duration(self.info or {}))

    def range_changed(self, *_):
        self.refresh_controls()
        self.update_estimate()

    def refresh_range(self):
        busy = self.operation is not None
        duration = engine.known_duration(self.info or {})
        self.range_buttons[0].state(["disabled"] if busy or self.info is None else ["!disabled"])
        self.range_buttons[1].state(["disabled"] if busy or duration is None else ["!disabled"])
        if self.range_mode.get() == "Full video":
            self.time_fields.grid_remove()
            self.range_detail.configure(text="Duration unavailable for clipping.", fg=MUTED)
            if self.info is not None and duration is None:
                self.range_detail.grid()
            else:
                self.range_detail.grid_remove()
            return True
        self.time_fields.grid()
        self.range_detail.grid()
        for entry in (self.start_entry, self.end_entry):
            entry.state(["disabled"] if busy else ["!disabled"])
        try:
            start, end = self.selected_time_range()
        except engine.DownloadError as error:
            self.range_detail.configure(text=str(error), fg=RED)
            return False
        self.range_detail.configure(text=f"Clip length  {engine.format_timestamp(end - start)}", fg=MUTED)
        return True

    def update_estimate(self):
        label = "Download clip" if self.range_mode.get() == "Time range" else "Download"
        self.download_label.set(f"{label} {self.output.get()}   ↓")
        self.size_label.set("—")
        if self.info is None or (self.mode.get() == "Video" and not self.quality.get()):
            return
        try:
            streams = engine.select_streams(self.info, self.output.get().lower(), self.selected_resolution())
            time_range = self.selected_time_range()
        except engine.DownloadError:
            return
        size = engine.estimate_download(streams)
        if size:
            if time_range is not None:
                start, end = time_range
                size *= (end - start) / engine.known_duration(self.info)
            self.size_label.set(f"{size / (1024 ** 2):,.1f} MB")

    def browse(self):
        current = Path(self.folder.get())
        chosen = filedialog.askdirectory(parent=self.root, title="Choose download folder", mustexist=True,
                                         initialdir=str(current) if current.is_dir() else initial_folder())
        if chosen:
            folder = Path(os.path.normpath(chosen))
            self.folder.set(str(folder))
            self.folder_entry.xview_moveto(1)
            remember_folder(folder)
            self.status("Save folder selected", str(folder), 0)

    def status(self, title, detail, percent, color=INK):
        self.status_title.configure(text=title, fg=color)
        self.status_detail.configure(text=detail)
        if percent is None:
            if str(self.progress["mode"]) != "indeterminate":
                self.progress.configure(mode="indeterminate")
                self.progress.start(14)
        else:
            if str(self.progress["mode"]) == "indeterminate":
                self.progress.stop()
                self.progress.configure(mode="determinate")
            self.progress.configure(value=percent)

    def refresh_controls(self):
        busy = self.operation is not None
        normal = ["disabled"] if busy else ["!disabled"]
        for control in (self.link_entry, self.analyze_button, self.folder_entry, self.browse_button, *self.mode_buttons):
            control.state(normal)
        self.format_combo.configure(state="disabled" if busy else "readonly")
        self.quality_combo.configure(state="readonly" if not busy and self.quality_combo["values"] else "disabled")
        ready = self.info is not None and (self.mode.get() == "Audio" or bool(self.quality.get()))
        valid_range = self.refresh_range()
        self.download_button.state(["disabled"] if busy or not ready or not valid_range else ["!disabled"])
        if busy:
            self.cancel_button.state(["!disabled"])
            self.cancel_button.grid(row=1, column=3, rowspan=2, sticky="e")
            self.open_button.grid_remove()
            self.folder_button.grid_remove()
        else:
            self.cancel_button.grid_remove()
            if self.saved_file is not None:
                self.open_button.grid(row=1, column=2, rowspan=2, padx=(0, 6), sticky="e")
                self.folder_button.grid(row=1, column=3, rowspan=2, sticky="e")
            else:
                self.open_button.grid_remove()
                self.folder_button.grid_remove()

    def run(self, action, work):
        operation = engine.Operation()
        self.operation = operation
        self.refresh_controls()

        def worker():
            try:
                self.events.put((action, work(operation)))
            except engine.Cancelled:
                self.events.put(("cancelled", None))
            except Exception as error:
                self.events.put(("error", (action, str(error) or type(error).__name__)))

        threading.Thread(target=worker, daemon=True).start()

    def analyze(self):
        if self.operation:
            return
        try:
            url = engine.youtube_url(self.url.get())
        except engine.DownloadError as error:
            self.status("Check the link", str(error), 0, RED)
            return
        self.clear_preview()
        self.status("Analyzing link", "Getting video details and available formats from YouTube.", None)
        self.run("analysis", lambda operation: (url, engine.inspect(operation, url)))

    def start_download(self):
        if self.operation or self.info is None:
            return
        try:
            time_range = self.selected_time_range()
        except engine.DownloadError as error:
            self.status("Check the time range", str(error), 0, RED)
            return
        raw_folder = self.folder.get().strip().strip('"')
        folder = Path(raw_folder).expanduser()
        if not raw_folder or not folder.is_absolute():
            self.status("Check the destination", "Browse to a folder or enter its full path.", 0, RED)
            return
        size = self.selected_resolution()
        rate = int(self.quality.get().split()[0]) if self.output.get() == "MP3" else 192
        self.saved_file = None
        self.status("Preparing download", "Connecting to YouTube.", None)
        url, info, container = self.analyzed_url, self.info, self.output.get().lower()

        def work(operation):
            result = engine.download(operation, url, info, folder, container, size, rate,
                                     lambda *update: self.events.put(("progress", update)), time_range=time_range)
            remember_folder(folder)
            return result

        self.run("download", work)

    def load_thumbnail(self, url, thumbnail):
        if not thumbnail or urlsplit(thumbnail).hostname not in {"i.ytimg.com", "img.youtube.com"}:
            return
        try:
            request = Request(thumbnail, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=8) as response:
                data = response.read(2_000_000)
            with Image.open(io.BytesIO(data)) as raw:
                image = raw.convert("RGB")
                image.thumbnail((1500, 900), Image.Resampling.LANCZOS)
            self.events.put(("thumbnail", (url, image)))
        except (OSError, ValueError):
            pass

    def check_events(self):
        while True:
            try:
                action, result = self.events.get_nowait()
            except queue.Empty:
                break
            if action == "progress":
                if self.operation and not self.operation.cancelled.is_set():
                    self.status(*result)
                continue
            if action == "thumbnail":
                url, image = result
                if url == self.analyzed_url:
                    self.thumbnail_source = image
                    self.schedule_thumbnail()
                continue
            self.operation = None
            if self.closing:
                self.root.destroy()
                return
            if action == "analysis":
                self.analyzed_url, self.info = result
                title = self.info.get("title") or "YouTube video"
                self.preview_title.configure(text=title if len(title) <= 100 else title[:97] + "…")
                channel = self.info.get("channel") or self.info.get("uploader") or ""
                if len(channel) > 50:
                    channel = channel[:47] + "…"
                self.preview_duration = duration_text(self.info.get("duration"))
                duration = engine.known_duration(self.info)
                self.end_time.set(engine.format_timestamp(duration) if duration is not None else "")
                self.preview_detail.configure(text=channel)
                highest = max(engine.resolutions(self.info), default=0)
                if highest:
                    self.source_resolution.configure(text=f"{highest}p")
                    self.source_label.grid()
                    self.source_resolution.grid()
                self.resize_preview_caption()
                self.schedule_thumbnail()
                self.refresh_quality()
                threading.Thread(target=self.load_thumbnail, args=(self.analyzed_url, self.info.get("thumbnail")),
                                 daemon=True).start()
                self.status("Ready to download", "Choose a format, download range and destination folder.", 0)
            elif action == "download":
                self.saved_file = result
                self.status("Download complete", result.name, 100, SUCCESS)
            elif action == "cancelled":
                self.status("Cancelled", "You can start again whenever you’re ready.", 0)
            elif action == "error":
                stage, detail = result
                detail = detail.replace("ERROR: ", "", 1)
                summary = detail.splitlines()[0][:240]
                self.status("Couldn’t analyze the link" if stage == "analysis" else "Download failed", summary, 0, RED)
                messagebox.showerror("TubeDrop", detail[:2500], parent=self.root)
            self.refresh_controls()
        self.root.after(65, self.check_events)

    def cancel(self):
        if self.operation and not self.operation.cancelled.is_set():
            self.operation.cancelled.set()
            self.cancel_button.state(["disabled"])
            self.status("Cancelling", "Stopping media processing and removing temporary files.", None)
            threading.Thread(target=self.operation.cancel, daemon=True).start()

    def open_path(self, path):
        try:
            os.startfile(path)
        except OSError as error:
            messagebox.showerror("TubeDrop", str(error), parent=self.root)

    def open_file(self):
        if self.saved_file:
            self.open_path(self.saved_file)

    def open_folder(self):
        if self.saved_file:
            self.open_path(self.saved_file.parent)

    def close(self):
        if self.operation:
            self.closing = True
            self.cancel()
        else:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    TubeDrop(root)
    root.mainloop()
