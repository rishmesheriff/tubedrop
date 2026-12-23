"""Studio Slate palette and Tk widget styles."""

import ctypes
from ctypes import wintypes
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


BACKGROUND = "#10181c"
CAPTION = "#202f34"
PANEL = "#19262b"
BEZEL = "#33484e"
FIELD = "#142126"
INK = "#edf5f4"
MUTED = "#a9c0c1"
BORDER = "#69878a"
ACCENT = "#58d9c4"
ACCENT_INK = "#102f2a"
FOCUS = "#9af0e0"
SUCCESS = "#9be4b8"
RED = "#ffb2a0"
PREVIEW = "#111c20"
SELECTED = "#244e4a"
FONT = ("Segoe UI", 10)
LABEL_FONT = ("Segoe UI Semibold", 10)


def configure_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=FONT, background=BACKGROUND, foreground=INK)
    images = []

    def paint(fill, outline, radius, base=PANEL):
        scale = 3
        extent = 44
        bitmap = Image.new("RGB", (extent * scale, extent * scale), base)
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

    def surface(element, default, states, radius=6, base=PANEL):
        style.element_create(element, "image", paint(*default, radius, base),
                             *((state, paint(*colors, radius, base)) for state, colors in states),
                             border=radius + 1, padding=0, sticky="nsew")

    def buttons(name, element, default, states, radius, padding, base=PANEL):
        surface(element, default, states, radius, base)
        style.layout(name, [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]}),
        ]})])
        style.configure(name, padding=padding, font=LABEL_FONT)

    buttons("TButton", "Midnight.button", (FIELD, BORDER), (
        ("disabled", ("#203035", "#2c4147")), ("focus", ("#243b40", FOCUS)),
        ("pressed", ("#2c4c50", FOCUS)), ("active", ("#24383d", "#649096")),
    ), 6, (14, 7))
    style.configure("TButton", foreground=INK)
    style.map("TButton", foreground=[("disabled", "#829a9e")])

    buttons("Toolbar.TButton", "Midnight.toolbar", ("#293d42", BORDER), (
        ("disabled", ("#243438", "#33484e")), ("focus", ("#2c4448", FOCUS)),
        ("pressed", ("#325056", FOCUS)), ("active", ("#30474b", "#649096")),
    ), 6, (13, 6), CAPTION)
    style.configure("Toolbar.TButton", foreground=INK)
    style.map("Toolbar.TButton", foreground=[("disabled", "#829a9e")])

    buttons("Primary.TButton", "Midnight.primary", (ACCENT, ACCENT), (
        ("disabled", ("#294247", "#34575b")), ("focus", ("#80e6d5", INK)),
        ("pressed", ("#41bfae", "#41bfae")), ("active", ("#80e6d5", "#80e6d5")),
    ), 6, (17, 9))
    style.configure("Primary.TButton", foreground=ACCENT_INK)
    style.map("Primary.TButton", foreground=[("disabled", "#a3bfc1")])

    surface("Midnight.field", (FIELD, BORDER), (
        ("disabled", ("#19282d", "#304448")), ("focus", (FIELD, FOCUS)),
    ))
    style.layout("TEntry", [("Midnight.field", {"sticky": "nsew", "children": [
        ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]}),
    ]})])
    style.configure("TEntry", foreground=INK, fieldbackground=FIELD, insertcolor=INK,
                    selectforeground=ACCENT_INK, selectbackground=ACCENT, padding=(10, 6))
    style.map("TEntry", foreground=[("disabled", MUTED)])
    arrow = Image.new("RGBA", (26, 12))
    ImageDraw.Draw(arrow).line([(6, 4), (10, 8), (14, 4)], fill=MUTED, width=2, joint="curve")
    style.element_create("Midnight.downarrow", "image", add_image(arrow))
    style.layout("TCombobox", [("Midnight.field", {"sticky": "nsew", "children": [
        ("Midnight.downarrow", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"sticky": "nsew", "children": [("Combobox.textarea", {"sticky": "nsew"})]}),
    ]})])
    style.configure("TCombobox", foreground=INK, fieldbackground=FIELD, padding=(10, 6),
                    selectforeground=ACCENT_INK, selectbackground=ACCENT)
    style.map("TCombobox", fieldbackground=[("disabled", "#19282d"), ("readonly", FIELD)],
              foreground=[("disabled", MUTED)])
    for setting, value in {
        "font": FONT, "background": FIELD, "foreground": INK,
        "selectBackground": ACCENT, "selectForeground": ACCENT_INK,
    }.items():
        root.option_add(f"*TCombobox*Listbox.{setting}", value)

    surface("Midnight.segment", (FIELD, BORDER), (
        (("disabled", "selected"), ("#253b3e", "#40585c")),
        ("disabled", ("#19282d", "#304448")),
        (("selected", "focus"), (SELECTED, FOCUS)),
        ("focus", (FIELD, FOCUS)), ("selected", (SELECTED, "#55bfb1")),
        ("active", ("#253a3f", BORDER)),
    ))
    style.layout("Mode.TRadiobutton", [("Midnight.segment", {"sticky": "nsew", "children": [
        ("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": ""})]}),
    ]})])
    style.configure("Mode.TRadiobutton", foreground=MUTED, font=LABEL_FONT, padding=(10, 5))
    style.map("Mode.TRadiobutton", foreground=[("disabled", "#829a9e"), ("selected", "#d2fff6")])
    style.configure("Vertical.TScrollbar", background="#33484e", troughcolor=FIELD,
                    bordercolor=FIELD, arrowcolor=MUTED, lightcolor="#33484e", darkcolor="#33484e")
    style.map("Vertical.TScrollbar", background=[("active", "#4e7075"), ("pressed", "#589a94")])
    for part, color in (("trough", "#283e43"), ("pbar", ACCENT)):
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
