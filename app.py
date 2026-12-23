import io
import json
import os
import queue
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tempfile import NamedTemporaryFile
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageOps, ImageTk

import engine
from midnight import (
    ACCENT, BACKGROUND, BEZEL, CAPTION, FIELD, FONT, INK, LABEL_FONT, MUTED,
    PANEL, PREVIEW, RED, SELECTED, SUCCESS,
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


def codec_text(codec):
    codec = (codec or "").split(".")[0].lower()
    for names, label in (
        (("avc1", "avc3", "h264"), "H.264"), (("hev1", "hvc1", "hevc"), "HEVC"),
        (("vp9", "vp09"), "VP9"), (("av1", "av01"), "AV1"), (("vp8",), "VP8"),
        (("mp4a", "aac"), "AAC"), (("opus",), "Opus"), (("vorbis",), "Vorbis"),
    ):
        if codec in names:
            return label
    return codec.upper() if codec and codec != "none" else "—"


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
        self.session = engine.YouTubeSession()
        self.last_error = None
        self.auth_problem = None
        self.drag_handle = None
        self.url = tk.StringVar()
        self.folder = tk.StringVar(value=initial_folder())
        self.mode = tk.StringVar(value="Video")
        self.range_mode = tk.StringVar(value="Full video")
        self.start_time = tk.StringVar(value="0:00")
        self.end_time = tk.StringVar()
        self.output = tk.StringVar(value="MP4")
        self.quality = tk.StringVar()
        self.quality_label = tk.StringVar(value="Resolution")
        self.session_label = tk.StringVar(value=self.session.label)
        self.source_duration_label = tk.StringVar(value="—")
        self.selection_label = tk.StringVar(value="—")
        self.video_stream_label = tk.StringVar(value="—")
        self.audio_stream_label = tk.StringVar(value="—")
        self.size_label = tk.StringVar(value="—")
        self.download_label = tk.StringVar(value="Download MP4")
        self.progress_label = tk.StringVar(value="0%")
        self.url.trace_add("write", self.link_changed)
        self.root.title("TubeDrop")
        width = min(1180, self.root.winfo_screenwidth() - 48)
        height = min(870, self.root.winfo_screenheight() - 95)
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(min(900, width), min(700, height))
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
        options.setdefault("anchor", "w")
        options.setdefault("justify", "left")
        return tk.Label(parent, text=text, bg=background, fg=color, font=font, **options)

    def build(self):
        header = tk.Frame(self.root, bg=CAPTION)
        header.pack(fill="x")
        header.columnconfigure(0, weight=1)
        self.label(header, "TubeDrop", background=CAPTION, font=("Segoe UI Semibold", 19)).grid(
            row=0, column=0, sticky="w", padx=24, pady=9)
        self.label(header, textvariable=self.session_label, background=CAPTION, color=MUTED).grid(
            row=0, column=1, sticky="e", padx=(0, 10))
        self.session_button = ttk.Button(header, text="Sign-in options", command=self.choose_session,
                                         style="Toolbar.TButton")
        self.session_button.grid(row=0, column=2, sticky="e", padx=(0, 24), pady=7)

        main = tk.Frame(self.root, bg=BACKGROUND)
        main.pack(fill="both", expand=True, padx=22, pady=(14, 15))

        source = tk.Frame(main, bg=PANEL, highlightbackground=BEZEL, highlightthickness=1)
        source.pack(fill="x", pady=(0, 14))
        source.columnconfigure(0, weight=1)
        self.label(source, "YouTube link", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=0, sticky="w", padx=14, pady=(7, 4))
        self.link_entry = ttk.Entry(source, textvariable=self.url)
        self.link_entry.grid(row=1, column=0, sticky="ew", padx=(14, 8), pady=(0, 9))
        self.link_entry.bind("<Return>", lambda _event: self.analyze())
        self.analyze_button = ttk.Button(source, text="Analyze link", command=self.analyze, style="Primary.TButton")
        self.analyze_button.grid(row=1, column=1, sticky="nsew", padx=(0, 14), pady=(0, 9))

        content = tk.Frame(main, bg=BACKGROUND)
        content.columnconfigure(0, weight=6, minsize=340, uniform="body")
        content.columnconfigure(1, weight=5, minsize=350, uniform="body")
        content.rowconfigure(0, weight=1)
        self.build_preview(content)
        self.build_options(content)
        self.build_status(main)
        content.pack(fill="both", expand=True)
        self.link_entry.focus_set()

    def build_preview(self, parent):
        preview = tk.Frame(parent, bg=PANEL, highlightbackground=BEZEL, highlightthickness=1)
        preview.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(1, weight=1)
        self.label(preview, "Source media", background=PANEL, font=("Segoe UI Semibold", 12)).grid(
            row=0, column=0, sticky="w", padx=15, pady=(10, 7))
        self.preview_image = tk.Canvas(preview, width=260, height=160, bg=PREVIEW, highlightthickness=0)
        self.preview_image.grid(row=1, column=0, sticky="nsew", padx=14)
        self.preview_image.bind("<Configure>", self.schedule_thumbnail)

        caption = tk.Frame(preview, bg=PANEL)
        caption.grid(row=2, column=0, sticky="ew", padx=15, pady=(7, 8))
        caption.columnconfigure(0, weight=1)
        self.preview_title = self.label(caption, "No video selected", background=PANEL,
                                        font=("Segoe UI Semibold", 13), wraplength=270)
        self.preview_title.grid(row=0, column=0, sticky="w")
        self.preview_detail = self.label(caption, "Analyze a YouTube link to view its details.",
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
        ranges.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 10))
        ranges.columnconfigure((0, 1), weight=1, uniform="range")
        tk.Frame(ranges, height=1, bg=BEZEL).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        range_header = tk.Frame(ranges, bg=PANEL)
        range_header.grid(row=1, column=0, columnspan=2, sticky="ew")
        range_header.columnconfigure(1, weight=1)
        self.label(range_header, "Download range", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=0, sticky="w", padx=(0, 9))
        range_choices = tk.Frame(range_header, bg=PANEL)
        range_choices.grid(row=0, column=1, sticky="ew")
        range_choices.columnconfigure((0, 1), weight=1, uniform="range-choice")
        self.range_buttons = []
        for column, value in enumerate(("Full video", "Time range")):
            button = ttk.Radiobutton(range_choices, text=value, variable=self.range_mode, value=value,
                                     style="Mode.TRadiobutton", command=self.range_changed)
            button.grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            self.range_buttons.append(button)

        self.range_canvas = tk.Canvas(ranges, height=44, bg=PANEL, highlightthickness=0)
        self.range_canvas.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.range_canvas.bind("<Configure>", self.draw_range)
        self.range_canvas.bind("<ButtonPress-1>", self.range_press)
        self.range_canvas.bind("<B1-Motion>", self.range_drag)
        self.range_canvas.bind("<ButtonRelease-1>", self.range_release)

        self.time_fields = tk.Frame(ranges, bg=PANEL)
        self.time_fields.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))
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
        self.range_detail.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(3, 0))
        ranges.bind("<Configure>", lambda event: self.range_detail.configure(wraplength=event.width))

    def build_options(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=BEZEL, highlightthickness=1)
        panel.grid(row=0, column=1, sticky="nsew")
        actions = tk.Frame(panel, bg=PANEL)
        actions.pack(side="bottom", fill="x", padx=15, pady=(8, 10))
        actions.columnconfigure(0, weight=1)
        scroll_area = tk.Frame(panel, bg=PANEL)
        scroll_area.pack(fill="both", expand=True, padx=15, pady=(10, 0))
        scroll_area.columnconfigure(0, weight=1)
        scroll_area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(scroll_area, bg=PANEL, highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(scroll_area, orient="vertical", command=canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        canvas.configure(yscrollcommand=scrollbar.set)
        form = tk.Frame(canvas, bg=PANEL)
        window = canvas.create_window(0, 0, anchor="nw", window=form)

        def resize_form(_event=None):
            if canvas.winfo_width() > 1:
                canvas.itemconfigure(window, width=canvas.winfo_width())
            canvas.configure(scrollregion=canvas.bbox("all"))
            if form.winfo_reqheight() > canvas.winfo_height():
                scrollbar.grid()
            else:
                scrollbar.grid_remove()
                canvas.yview_moveto(0)

        def scroll_form(event):
            widget = event.widget
            while widget is not None and widget is not scroll_area:
                widget = getattr(widget, "master", None)
            if widget is scroll_area and scrollbar.winfo_ismapped():
                canvas.yview_scroll(-int(event.delta / 120), "units")
                return "break"

        canvas.bind("<Configure>", resize_form)
        form.bind("<Configure>", resize_form)
        self.root.bind("<MouseWheel>", scroll_form, add="+")
        form.columnconfigure(0, weight=1)
        self.label(form, "Output settings", background=PANEL, font=("Segoe UI Semibold", 12)).grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        modes = tk.Frame(form, bg=PANEL)
        modes.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        modes.columnconfigure((0, 1), weight=1, uniform="mode")
        self.mode_buttons = []
        for column, mode in enumerate(("Video", "Audio")):
            button = ttk.Radiobutton(modes, text=mode, variable=self.mode, value=mode,
                                     style="Mode.TRadiobutton", command=self.mode_changed)
            button.grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            self.mode_buttons.append(button)

        choices = tk.Frame(form, bg=PANEL)
        choices.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        choices.columnconfigure((0, 1), weight=1, uniform="choices")
        self.label(choices, "File format", background=PANEL, font=LABEL_FONT).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.label(choices, textvariable=self.quality_label, background=PANEL, font=LABEL_FONT).grid(
            row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 5))
        self.format_combo = ttk.Combobox(choices, textvariable=self.output, values=engine.VIDEO_FORMATS,
                                         state="readonly", width=12)
        self.format_combo.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        self.format_combo.bind("<<ComboboxSelected>>", self.format_changed)
        self.quality_combo = ttk.Combobox(choices, textvariable=self.quality, state="disabled", width=12)
        self.quality_combo.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        self.quality_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_estimate())

        self.label(form, "Save to folder", background=PANEL, font=LABEL_FONT).grid(row=3, column=0, sticky="w", pady=(0, 5))
        destination = tk.Frame(form, bg=PANEL)
        destination.grid(row=4, column=0, sticky="ew")
        destination.columnconfigure(0, weight=1)
        self.folder_entry = ttk.Entry(destination, textvariable=self.folder)
        self.folder_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.browse_button = ttk.Button(destination, text="Browse…", command=self.browse)
        self.browse_button.grid(row=0, column=1, sticky="nsew")

        tk.Frame(form, height=1, bg=BEZEL).grid(row=5, column=0, sticky="ew", pady=(12, 9))
        details = tk.Frame(form, bg=PANEL)
        details.grid(row=6, column=0, sticky="ew")
        details.columnconfigure((0, 1), weight=1, uniform="metadata")
        self.label(details, "Download details", background=PANEL, font=("Segoe UI Semibold", 12)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 7))
        for index, (label, value) in enumerate((
            ("Source duration", self.source_duration_label), ("Selected duration", self.selection_label),
            ("Video stream", self.video_stream_label), ("Audio stream", self.audio_stream_label),
        )):
            cell = tk.Frame(details, bg=PANEL)
            cell.grid(row=1 + index // 2, column=index % 2, sticky="ew", pady=(0, 10),
                      padx=(0, 6) if index % 2 == 0 else (6, 0))
            self.label(cell, label, background=PANEL, color=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            self.label(cell, textvariable=value, background=PANEL, font=LABEL_FONT).pack(anchor="w", pady=(2, 0))

        tk.Frame(actions, height=1, bg=BEZEL).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.label(actions, "Estimated download", background=PANEL, color=MUTED, font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="sw")
        self.label(actions, textvariable=self.size_label, background=PANEL, font=("Segoe UI Semibold", 13)).grid(
            row=2, column=0, sticky="nw")
        self.download_button = ttk.Button(actions, textvariable=self.download_label,
                                          command=self.start_download, style="Primary.TButton")
        self.download_button.grid(row=1, column=1, rowspan=2, sticky="e", padx=(8, 0))
        self.download_button.state(["disabled"])

    def build_status(self, parent):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BEZEL, highlightthickness=1)
        frame.pack(side="bottom", fill="x", pady=(13, 0))
        footer = tk.Frame(frame, bg=PANEL)
        footer.pack(fill="x", padx=14, pady=(7, 7))
        footer.columnconfigure(0, weight=1)
        self.status_title = self.label(footer, "Ready", background=PANEL, font=LABEL_FONT)
        self.status_title.grid(row=0, column=0, sticky="w")
        actions = tk.Frame(footer, bg=PANEL)
        actions.grid(row=0, column=1, sticky="e")
        self.cancel_button = ttk.Button(actions, text="Cancel", command=self.cancel)
        self.open_button = ttk.Button(actions, text="Open file", command=self.open_file)
        self.folder_button = ttk.Button(actions, text="Open folder", command=self.open_folder)
        self.recover_button = ttk.Button(actions, text="Sign-in options", command=self.choose_session)
        self.youtube_button = ttk.Button(actions, text="Open YouTube", command=self.open_youtube)
        self.details_button = ttk.Button(actions, text="Error details", command=self.show_error_details)
        self.status_detail = self.label(footer, "Analyze a link to get started.", background=PANEL,
                                        color=MUTED, font=("Segoe UI", 9), wraplength=760)
        self.status_detail.grid(row=1, column=0, columnspan=2, sticky="w", pady=(1, 4))
        footer.bind("<Configure>", lambda event: self.status_detail.configure(wraplength=max(220, event.width)))
        progress_row = tk.Frame(footer, bg=PANEL)
        progress_row.grid(row=2, column=0, columnspan=2, sticky="ew")
        progress_row.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(progress_row, mode="determinate")
        self.progress.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.label(progress_row, textvariable=self.progress_label, background=PANEL, color=MUTED,
                   font=("Segoe UI Semibold", 9), anchor="e", width=8).grid(row=0, column=1, sticky="e")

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
        canvas.delete("all")
        if self.thumbnail_source is not None:
            image = ImageOps.contain(self.thumbnail_source, (width, height), Image.Resampling.LANCZOS)
            self.thumbnail_image = ImageTk.PhotoImage(image, master=self.root)
            canvas.create_image(width // 2, height // 2, image=self.thumbnail_image)
        else:
            self.thumbnail_image = None
            x, y = width // 2, height // 2
            canvas.create_rectangle(x - 26, y - 18, x + 26, y + 18, outline="#789498", width=2)
            canvas.create_polygon(x - 5, y - 8, x - 5, y + 8, x + 9, y, fill=MUTED, outline="")
        if self.preview_duration:
            stamp = canvas.create_text(width - 12, height - 11, text=self.preview_duration,
                                       fill=INK, font=("Segoe UI Semibold", 9), anchor="se")
            left, top, right, bottom = canvas.bbox(stamp)
            background = canvas.create_rectangle(left - 4, top - 2, right + 4, bottom + 2,
                                                 fill=PREVIEW, outline="")
            canvas.tag_lower(background, stamp)

    def draw_range(self, _event=None):
        canvas = self.range_canvas
        width = canvas.winfo_width()
        if width < 32:
            return
        canvas.delete("all")
        left, right = 10, width - 10
        canvas.create_rectangle(left, 8, right, 23, fill=FIELD, outline=BEZEL)
        duration = engine.known_duration(self.info or {})
        if duration is None:
            canvas.create_text(left, 36, text="0:00", anchor="w", fill=MUTED, font=("Segoe UI", 8))
            canvas.create_text(right, 36, text="—", anchor="e", fill=MUTED, font=("Segoe UI", 8))
            return
        for fraction in (0, 0.25, 0.5, 0.75, 1):
            x = left + fraction * (right - left)
            canvas.create_line(x, 23, x, 28, fill=BEZEL)
        for fraction, anchor in ((0, "w"), (0.5, "center"), (1, "e")):
            x = left + fraction * (right - left)
            canvas.create_text(x, 36, text=engine.format_timestamp(duration * fraction),
                               anchor=anchor, fill=MUTED, font=("Segoe UI", 8))
        try:
            selection = self.selected_time_range()
        except engine.DownloadError:
            return
        start, end = selection if selection is not None else (0, duration)
        first = left + start / duration * (right - left)
        last = left + end / duration * (right - left)
        canvas.create_rectangle(first, 8, last, 23, fill=SELECTED, outline=ACCENT)
        if selection is not None:
            for x in (first, last):
                canvas.create_rectangle(x - 3, 5, x + 3, 26, fill=ACCENT, outline=ACCENT)

    def range_press(self, event):
        if self.operation or self.range_mode.get() != "Time range" or self.info is None:
            return
        try:
            start, end = self.selected_time_range()
        except engine.DownloadError:
            return
        duration = engine.known_duration(self.info)
        available = max(1, self.range_canvas.winfo_width() - 20)
        position = (event.x - 10) / available * duration
        self.drag_handle = self.start_time if abs(position - start) <= abs(position - end) else self.end_time
        self.range_drag(event)

    def range_drag(self, event):
        if self.drag_handle is None or self.operation:
            return
        duration = engine.known_duration(self.info or {})
        if duration is None:
            return
        available = max(1, self.range_canvas.winfo_width() - 20)
        position = max(0, min(duration, round((event.x - 10) / available * duration, 3)))
        try:
            start, end = self.selected_time_range()
        except engine.DownloadError:
            self.drag_handle = None
            return
        if self.drag_handle is self.start_time:
            position = min(position, max(0, end - 0.001))
        else:
            position = max(position, min(duration, start + 0.001))
        self.drag_handle.set(engine.format_timestamp(position))

    def range_release(self, _event):
        self.drag_handle = None

    def link_changed(self, *_):
        if self.info is not None:
            self.clear_preview()
            self.status("Ready", "Analyze the new link to view available formats.", 0)
            self.refresh_controls()
        elif self.last_error is not None:
            self.status("Ready", "Analyze the new link to view available formats.", 0)
            self.refresh_controls()

    def clear_preview(self):
        self.info = self.analyzed_url = None
        self.range_mode.set("Full video")
        self.start_time.set("0:00")
        self.end_time.set("")
        self.thumbnail_source = None
        self.preview_duration = ""
        self.preview_title.configure(text="No video selected")
        self.preview_detail.configure(text="Analyze a YouTube link to view its details.")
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
            if duration is not None:
                detail = f"Full duration  {engine.format_timestamp(duration)}"
            elif self.info is not None:
                detail = "Duration unavailable for clipping."
            else:
                detail = "Analyze a link to set a download range."
            self.range_detail.configure(text=detail, fg=MUTED)
            self.range_detail.grid()
            self.draw_range()
            return True
        self.time_fields.grid()
        self.range_detail.grid()
        for entry in (self.start_entry, self.end_entry):
            entry.state(["disabled"] if busy else ["!disabled"])
        try:
            start, end = self.selected_time_range()
        except engine.DownloadError as error:
            self.range_detail.configure(text=str(error), fg=RED)
            self.draw_range()
            return False
        self.range_detail.configure(text=f"Clip length  {engine.format_timestamp(end - start)}", fg=MUTED)
        self.draw_range()
        return True

    def update_estimate(self):
        label = "Download clip" if self.range_mode.get() == "Time range" else "Download"
        self.download_label.set(f"{label} {self.output.get()}")
        for variable in (self.source_duration_label, self.selection_label, self.video_stream_label,
                         self.audio_stream_label, self.size_label):
            variable.set("—")
        duration = engine.known_duration(self.info or {})
        if duration is not None:
            self.source_duration_label.set(engine.format_timestamp(duration))
        try:
            time_range = self.selected_time_range()
        except engine.DownloadError:
            time_range = None
            valid = False
        else:
            valid = True
            if duration is not None:
                selected = time_range[1] - time_range[0] if time_range is not None else duration
                self.selection_label.set(engine.format_timestamp(selected))
        if self.info is None or (self.mode.get() == "Video" and not self.quality.get()):
            return
        try:
            streams = engine.select_streams(self.info, self.output.get().lower(), self.selected_resolution())
        except engine.DownloadError:
            return
        video = next((item for item in streams if engine.has_stream(item, "v")), None)
        audio = next((item for item in streams if engine.has_stream(item, "a")), None)
        if self.mode.get() == "Video" and video:
            detail = codec_text(video.get("vcodec"))
            fps = video.get("fps")
            if isinstance(fps, (int, float)) and fps > 0:
                detail += f" · {fps:g} fps"
            self.video_stream_label.set(detail)
        if audio:
            detail = codec_text(audio.get("acodec"))
            bitrate = audio.get("abr")
            if isinstance(bitrate, (int, float)) and bitrate > 0:
                detail += f" · {bitrate:g} kbps"
            self.audio_stream_label.set(detail)
        size = engine.estimate_download(streams)
        if size and valid:
            if time_range is not None:
                start, end = time_range
                size *= (end - start) / duration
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
            self.refresh_controls()

    def open_youtube(self):
        try:
            url = engine.youtube_url(self.url.get())
        except engine.DownloadError:
            url = "https://www.youtube.com/"
        webbrowser.open(url)

    def choose_session(self):
        if self.operation:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("YouTube sign-in options")
        dialog.transient(self.root)
        dialog.configure(bg=PANEL, padx=22, pady=18)
        dialog.resizable(False, False)
        dialog.columnconfigure(0, weight=1)
        dialog.grab_set()

        self.label(dialog, "YouTube connection", background=PANEL,
                   font=("Segoe UI Semibold", 17)).grid(row=0, column=0, sticky="w")
        self.label(dialog, "If YouTube requests sign-in, open the video in the browser you plan to use and sign in. "
                   "Choose that browser below, or use a cookies file.", background=PANEL,
                   color=MUTED, wraplength=465).grid(row=1, column=0, sticky="ew", pady=(7, 15))
        choices = {"Public access": None, **{browser.capitalize(): browser for browser in engine.BROWSERS},
                   "Cookies file": "file"}
        selection = tk.StringVar(value=self.session.label)
        cookie_path = tk.StringVar(value=str(self.session.cookie_file or ""))
        self.label(dialog, "Connection method", background=PANEL, font=LABEL_FONT).grid(
            row=2, column=0, sticky="w", pady=(0, 5))
        combo = ttk.Combobox(dialog, values=tuple(choices), textvariable=selection, state="readonly")
        combo.grid(row=3, column=0, sticky="ew")

        file_row = tk.Frame(dialog, bg=PANEL)
        file_row.grid(row=4, column=0, sticky="ew", pady=(9, 0))
        file_row.columnconfigure(0, weight=1)
        self.label(file_row, "YouTube cookies.txt file", background=PANEL, font=LABEL_FONT).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        file_entry = ttk.Entry(file_row, textvariable=cookie_path)
        file_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))

        def browse_cookies():
            path = filedialog.askopenfilename(parent=dialog, title="Choose your YouTube cookies file",
                                              filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
            if path:
                cookie_path.set(path)

        ttk.Button(file_row, text="Browse…", command=browse_cookies).grid(row=1, column=1, sticky="ew")
        guidance = self.label(dialog, background=PANEL, color=MUTED, wraplength=465)
        guidance.grid(row=5, column=0, sticky="ew", pady=(10, 0))

        def change_method(_event=None):
            method = choices[selection.get()]
            if method == "file":
                file_row.grid()
                guidance.configure(text="Choose an exported YouTube cookies file in Netscape format. "
                                        "TubeDrop uses a temporary copy and leaves your file intact.")
            else:
                file_row.grid_remove()
                if method is None:
                    guidance.configure(text="Use public access for videos that do not require sign-in.")
                elif method == "firefox":
                    guidance.configure(text="Use Firefox's current signed-in YouTube session. "
                                            "If Firefox is not your default browser, open it manually before retrying.")
                else:
                    guidance.configure(text="Open the video in this browser first, manually if it is not your default. "
                                            "Close the browser completely "
                                            "before retrying. If Windows blocks cookie access, try Firefox "
                                            "or a cookies file.")
        combo.bind("<<ComboboxSelected>>", change_method)
        change_method()
        self.label(dialog, "Only use a browser session when needed. TubeDrop passes the selected local cookies "
                   "to yt-dlp and keeps the connection choice for this app session.", background=PANEL,
                   color=MUTED, font=("Segoe UI", 9), wraplength=465).grid(
            row=6, column=0, sticky="ew", pady=(12, 8))
        error_label = self.label(dialog, background=PANEL, color=RED, wraplength=465)
        error_label.grid(row=7, column=0, sticky="ew")

        def apply_session():
            method = choices[selection.get()]
            if method == "file":
                if not cookie_path.get().strip():
                    error_label.configure(text="Choose a cookies.txt file.")
                    return
                path = Path(cookie_path.get().strip().strip('"')).expanduser()
                if not path.is_file():
                    error_label.configure(text="Choose an existing cookies.txt file.")
                    return
                session = engine.YouTubeSession(cookie_file=path)
            else:
                session = engine.YouTubeSession(browser=method)
            self.session = session
            self.session_label.set(session.label if method is None else f"{session.label} session")
            dialog.destroy()
            if self.url.get().strip():
                self.analyze()
            else:
                self.clear_preview()
                self.status("Connection method selected", f"TubeDrop will use {session.label} for the next analysis.", 0)
                self.refresh_controls()

        actions = tk.Frame(dialog, bg=PANEL)
        actions.grid(row=8, column=0, sticky="ew", pady=(8, 0))
        actions.columnconfigure(0, weight=1)
        ttk.Button(actions, text="Open default browser", command=self.open_youtube).grid(row=0, column=0, sticky="w")
        ttk.Button(actions, text="Cancel", command=dialog.destroy).grid(row=0, column=1, padx=7)
        ttk.Button(actions, text="Use connection", command=apply_session, style="Primary.TButton").grid(row=0, column=2)
        ttk.Button(dialog, text="Cookie file help", command=lambda: webbrowser.open(
            "https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies")).grid(
            row=9, column=0, sticky="w", pady=(9, 0))
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        combo.focus_set()
        dialog.update_idletasks()
        dialog.geometry(f"+{self.root.winfo_rootx() + max(10, (self.root.winfo_width() - dialog.winfo_width()) // 2)}"
                        f"+{self.root.winfo_rooty() + max(10, (self.root.winfo_height() - dialog.winfo_height()) // 2)}")

    def status(self, title, detail, percent, color=INK):
        self.last_error = self.auth_problem = None
        for control in (self.recover_button, self.youtube_button, self.details_button):
            control.grid_remove()
        self.status_title.configure(text=title, fg=color)
        self.status_detail.configure(text=detail)
        if percent is None:
            self.progress_label.set("Working")
            if str(self.progress["mode"]) != "indeterminate":
                self.progress.configure(mode="indeterminate")
                self.progress.start(14)
        else:
            self.progress_label.set(f"{percent:.0f}%")
            if str(self.progress["mode"]) == "indeterminate":
                self.progress.stop()
                self.progress.configure(mode="determinate")
            self.progress.configure(value=percent)

    def show_failure(self, stage, message):
        detail = message.replace("ERROR: ", "", 1)
        problem = engine.authentication_error(detail)
        if problem == "YouTube requires sign-in":
            guidance = ("Open the video on YouTube and sign in, then select that browser in Sign-in options."
                        if self.session.label == "Public access" else
                        "YouTube did not accept this session. Verify the video plays in your browser, "
                        "then retry with a fresh session.")
            self.status(problem, guidance, 0, RED)
        elif problem:
            guidance = ("Choose a valid exported YouTube cookies.txt file and retry." if self.session.cookie_file else
                        "Try closing the selected browser completely, or choose Firefox or a cookies file.")
            self.status(problem, guidance, 0, RED)
        else:
            summary = detail.splitlines()[0][:220]
            self.status("Couldn’t analyze the link" if stage == "analysis" else "Download failed",
                        summary, 0, RED)
        self.last_error = detail
        self.auth_problem = problem

    def show_error_details(self):
        if self.last_error:
            messagebox.showerror("TubeDrop — Error details", self.last_error[:2500], parent=self.root)

    def refresh_controls(self):
        busy = self.operation is not None
        normal = ["disabled"] if busy else ["!disabled"]
        for control in (self.link_entry, self.analyze_button, self.folder_entry, self.browse_button,
                        self.session_button, *self.mode_buttons):
            control.state(normal)
        self.format_combo.configure(state="disabled" if busy else "readonly")
        self.quality_combo.configure(state="readonly" if not busy and self.quality_combo["values"] else "disabled")
        ready = self.info is not None and (self.mode.get() == "Audio" or bool(self.quality.get()))
        valid_range = self.refresh_range()
        self.download_button.state(["disabled"] if busy or not ready or not valid_range else ["!disabled"])
        for control in (self.cancel_button, self.open_button, self.folder_button, self.recover_button,
                        self.youtube_button, self.details_button):
            control.grid_remove()
        if busy:
            self.cancel_button.state(["disabled"] if self.operation.cancelled.is_set() else ["!disabled"])
            self.cancel_button.grid(row=0, column=0)
        elif self.last_error:
            if self.auth_problem:
                self.recover_button.grid(row=0, column=0, padx=(0, 6))
                self.youtube_button.grid(row=0, column=1, padx=(0, 6))
            self.details_button.grid(row=0, column=2)
        elif self.saved_file is not None:
            self.open_button.grid(row=0, column=0, padx=(0, 6))
            self.folder_button.grid(row=0, column=1)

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
            self.refresh_controls()
            return
        self.clear_preview()
        self.status("Analyzing link", "Getting video details and available formats from YouTube.", None)
        session = self.session
        self.run("analysis", lambda operation: (url, engine.inspect(operation, url, session=session)))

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
        session = self.session

        def work(operation):
            result = engine.download(operation, url, info, folder, container, size, rate,
                                     lambda *update: self.events.put(("progress", update)),
                                     time_range=time_range, session=session)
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
                self.show_failure(stage, detail)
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
