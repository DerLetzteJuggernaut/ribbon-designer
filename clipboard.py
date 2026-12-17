"""Zwischenablage für Ribbon Designer – Strg+C / Strg+V, auch mit anderen Programmen.

Kopieren legt unter Windows gleichzeitig ab:
  * ein eigenes Format „RibbonDesigner.Data“ (JSON) – zum Einfügen in einen anderen Ribbon Designer
  * das Bild als PNG (mit Transparenz) und als DIB – zum Einfügen in Paint, Discord, Word, Browser …
Einfügen nimmt zuerst eigene Daten, sonst ein Bild (z. B. „Bild kopieren“ im Browser, Screenshot,
in Explorer kopierte Bilddatei).
Auf anderen Systemen wird ersatzweise Text über Tk benutzt.
"""
from __future__ import annotations

import io
import json
import os
import sys
import time

from PIL import Image

MARK = "RibbonDesigner/1:"
FORMAT = "RibbonDesigner.Data"
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")
WIN = sys.platform.startswith("win")


# --------------------------------------------------------------------------- Windows
def _api():
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32.OpenClipboard.argtypes = [wintypes.HWND]
    u32.OpenClipboard.restype = wintypes.BOOL
    u32.CloseClipboard.restype = wintypes.BOOL
    u32.EmptyClipboard.restype = wintypes.BOOL
    u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    u32.SetClipboardData.restype = wintypes.HANDLE
    u32.GetClipboardData.argtypes = [wintypes.UINT]
    u32.GetClipboardData.restype = wintypes.HANDLE
    u32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    u32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    u32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    u32.RegisterClipboardFormatW.restype = wintypes.UINT
    k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalSize.argtypes = [wintypes.HGLOBAL]
    k32.GlobalSize.restype = ctypes.c_size_t
    k32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    return ctypes, u32, k32


def _open(u32):
    for _ in range(20):          # andere Programme halten die Zwischenablage manchmal kurz fest
        if u32.OpenClipboard(None):
            return True
        time.sleep(0.025)
    return False


def _win_put(data, image):
    ctypes, u32, k32 = _api()

    def put(fmt, raw):
        h = k32.GlobalAlloc(0x0002, len(raw))  # GMEM_MOVEABLE
        p = k32.GlobalLock(h)
        ctypes.memmove(p, raw, len(raw))
        k32.GlobalUnlock(h)
        if not u32.SetClipboardData(fmt, h):
            k32.GlobalFree(h)

    if not _open(u32):
        return False
    try:
        u32.EmptyClipboard()
        put(u32.RegisterClipboardFormatW(FORMAT), json.dumps(data).encode("utf-8") + b"\0")
        if image is not None:
            buf = io.BytesIO()
            image.save(buf, "PNG")
            put(u32.RegisterClipboardFormatW("PNG"), buf.getvalue())
            flat = Image.new("RGB", image.size, (255, 255, 255))   # Programme ohne Transparenz: weißer Grund
            flat.paste(image, (0, 0), image.getchannel("A"))
            buf = io.BytesIO()
            flat.save(buf, "DIB")
            put(8, buf.getvalue())  # CF_DIB
    finally:
        u32.CloseClipboard()
    return True


def _win_get_data():
    ctypes, u32, k32 = _api()
    fmt = u32.RegisterClipboardFormatW(FORMAT)
    if not u32.IsClipboardFormatAvailable(fmt) or not _open(u32):
        return None
    try:
        h = u32.GetClipboardData(fmt)
        if not h:
            return None
        p = k32.GlobalLock(h)
        try:
            raw = ctypes.string_at(p, k32.GlobalSize(h))
        finally:
            k32.GlobalUnlock(h)
    finally:
        u32.CloseClipboard()
    try:
        return json.loads(raw.split(b"\0", 1)[0].decode("utf-8"))
    except ValueError:
        return None


# --------------------------------------------------------------------------- öffentlich
def put(root, data, image=None):
    """data (JSON-fähig) und optional ein Bild in die Zwischenablage legen."""
    if WIN:
        try:
            if _win_put(data, image):
                return
        except Exception:  # noqa: BLE001 – Ersatzweg unten
            pass
    root.clipboard_clear()
    root.clipboard_append(MARK + json.dumps(data))


def get(root):
    """Inhalt der Zwischenablage: ("data", dict) | ("image", Bild) | (None, None)."""
    if WIN:
        try:
            d = _win_get_data()
            if d is not None:
                return "data", d
        except Exception:  # noqa: BLE001
            pass
    text = ""
    try:
        text = root.clipboard_get()
    except Exception:  # noqa: BLE001 – leer oder kein Text
        pass
    if text.startswith(MARK):
        try:
            return "data", json.loads(text[len(MARK):])
        except ValueError:
            pass
    try:
        from PIL import ImageGrab
        got = ImageGrab.grabclipboard()
    except Exception:  # noqa: BLE001 – z. B. Linux ohne xclip
        got = None
    if isinstance(got, Image.Image):
        return "image", got.convert("RGBA")
    if isinstance(got, list):  # im Explorer kopierte Dateien
        for f in got:
            if str(f).lower().endswith(IMAGE_EXT) and os.path.isfile(f):
                try:
                    return "image", Image.open(f).convert("RGBA")
                except OSError:
                    pass
    t = text.strip().strip('"')
    if t.lower().endswith(IMAGE_EXT) and os.path.isfile(t):   # kopierter Dateipfad
        try:
            return "image", Image.open(t).convert("RGBA")
        except OSError:
            pass
    return None, None
