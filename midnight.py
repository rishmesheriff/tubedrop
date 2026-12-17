"""The Midnight desktop palette and Tk widget styles."""

import ctypes
from ctypes import wintypes
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


BACKGROUND = "#151629"
CAPTION = "#1a1b31"
PANEL = "#1c1d34"
BEZEL = "#3d3b60"
FIELD = "#1b1d35"
INK = "#f7f6ff"
MUTED = "#bbbcd3"
BORDER = "#55577d"
ACCENT = "#d4beff"
ACCENT_INK = "#241739"
FOCUS = "#c59fff"
SUCCESS = "#badfc9"
RED = "#ffb6c0"
FONT = ("Segoe UI", 10)
LABEL_FONT = ("Segoe UI Semibold", 10)


def configure_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=FONT, background=BACKGROUND, foreground=INK)
    images = []

    def paint(fill, outline, radius):
        scale = 3
        extent = 44
        bitmap = Image.new("RGBA", (extent * scale, extent * scale))
        ImageDraw.Draw(bitmap).rounded_rectangle(
            (0, 0, extent * scale - 1, extent * scale - 1), radius=radius * scale,
            fill=fill, outline=outline, width=scale,
        )
        photo = ImageTk.PhotoImage(bitmap.resize((extent, extent), Image.Resampling.LANCZOS), master=root)
        images.append(photo)
        return photo

    def add_image(bitmap):
        photo = ImageTk.PhotoImage(bitmap, master=root)
        images.append(photo)
        return photo

    def surface(element, default, states, radius=8):
        style.element_create(element, "image", paint(*default, radius),
                             *((state, paint(*colors, radius)) for state, colors in states),
                             border=radius + 1, padding=0, sticky="nsew")

    def buttons(name, element, default, states, radius, padding):
        surface(element, default, states, radius)
        style.layout(name, [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]}),
        ]})])
        style.configure(name, padding=padding, font=LABEL_FONT)

    buttons("TButton", "Midnight.button", (FIELD, BORDER), (
        ("disabled", ("#20223a", "#3d3f5b")), ("focus", ("#292745", FOCUS)),
        ("pressed", ("#373055", FOCUS)), ("active", ("#2a2b49", "#8d83b5")),
    ), 8, (15, 8))
    style.configure("TButton", foreground=INK)
    style.map("TButton", foreground=[("disabled", "#9a9bb6")])

    buttons("Primary.TButton", "Midnight.primary", (ACCENT, ACCENT), (
        ("disabled", ("#373052", "#4e426d")), ("focus", ("#e7d7ff", INK)),
        ("pressed", ("#b59ae8", "#b59ae8")), ("active", ("#e4d4ff", "#e4d4ff")),
    ), 16, (17, 9))
    style.configure("Primary.TButton", foreground=ACCENT_INK)
    style.map("Primary.TButton", foreground=[("disabled", "#b9b1d0")])

    surface("Midnight.field", (FIELD, BORDER), (
        ("disabled", ("#191b31", "#3b3e60")), ("focus", (FIELD, FOCUS)),
    ))
    style.layout("TEntry", [("Midnight.field", {"sticky": "nsew", "children": [
        ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]}),
    ]})])
    style.configure("TEntry", foreground=INK, fieldbackground=FIELD, insertcolor=INK,
                    selectforeground=ACCENT_INK, selectbackground=ACCENT, padding=(11, 8))
    style.map("TEntry", foreground=[("disabled", MUTED)])
    arrow = Image.new("RGBA", (26, 12))
    ImageDraw.Draw(arrow).line([(6, 4), (10, 8), (14, 4)], fill=MUTED, width=2, joint="curve")
    style.element_create("Midnight.downarrow", "image", add_image(arrow))
    style.layout("TCombobox", [("Midnight.field", {"sticky": "nsew", "children": [
        ("Midnight.downarrow", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"sticky": "nsew", "children": [("Combobox.textarea", {"sticky": "nsew"})]}),
    ]})])
    style.configure("TCombobox", foreground=INK, fieldbackground=FIELD, padding=(10, 7),
                    selectforeground=ACCENT_INK, selectbackground=ACCENT)
    style.map("TCombobox", fieldbackground=[("disabled", "#191b31"), ("readonly", FIELD)],
              foreground=[("disabled", MUTED)])
    for setting, value in {
        "font": FONT, "background": FIELD, "foreground": INK,
        "selectBackground": ACCENT, "selectForeground": ACCENT_INK,
    }.items():
        root.option_add(f"*TCombobox*Listbox.{setting}", value)

    surface("Midnight.segment", (FIELD, BORDER), (
        (("disabled", "selected"), ("#26253e", "#474565")),
        ("disabled", ("#191b31", "#3b3e60")),
        (("selected", "focus"), ("#382e59", FOCUS)),
        ("focus", (FIELD, FOCUS)), ("selected", ("#30294e", "#746697")),
        ("active", ("#292b47", BORDER)),
    ))
    style.layout("Mode.TRadiobutton", [("Midnight.segment", {"sticky": "nsew", "children": [
        ("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": ""})]}),
    ]})])
    style.configure("Mode.TRadiobutton", foreground=MUTED, font=LABEL_FONT, padding=(10, 7))
    style.map("Mode.TRadiobutton", foreground=[("disabled", "#9a9bb6"), ("selected", "#e4d8ff")])
    for part, color in (("trough", "#292b48"), ("pbar", ACCENT)):
        style.element_create(f"Midnight.{part}", "image", add_image(Image.new("RGB", (5, 6), color)), sticky="nsew")
    style.layout("Horizontal.TProgressbar", [("Midnight.trough", {"sticky": "nsew", "children": [
        ("Midnight.pbar", {"side": "left", "sticky": "ns"}),
    ]})])
    root.midnight_images = images


def set_caption(root):
    """Keep the native window controls and match their colors on Windows 11."""
    if not hasattr(ctypes, "windll"):
        return
    get_ancestor = ctypes.windll.user32.GetAncestor
    get_ancestor.argtypes = (wintypes.HWND, wintypes.UINT)
    get_ancestor.restype = wintypes.HWND
    handle = get_ancestor(root.winfo_id(), 2)
    if not handle:
        return
    set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    set_attribute.argtypes = (wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)
    for attribute, value in (
        (20, wintypes.BOOL(True)),
        (35, wintypes.DWORD(int.from_bytes(bytes.fromhex(CAPTION[1:]), "little"))),
        (36, wintypes.DWORD(int.from_bytes(bytes.fromhex(INK[1:]), "little"))),
    ):
        set_attribute(handle, attribute, ctypes.byref(value), ctypes.sizeof(value))
