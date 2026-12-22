"""Schriften: mitgelieferte (Ordner „schriften“) und alle auf dem PC installierten.

Gespeichert wird nur der Name der Schrift. Fehlt sie auf einem anderen PC, wird die Standardschrift benutzt.
"""
from __future__ import annotations

import os
import subprocess
import sys

from PIL import ImageFont

STANDARD = "Standard"
FONT_DIR = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "schriften")
BUNDLED = {
    "Cinzel": "Cinzel-Bold.ttf",
    "EB Garamond": "EBGaramond-SemiBold.ttf",
    "Great Vibes": "GreatVibes-Regular.ttf",
    "UnifrakturCook": "UnifrakturCook-Bold.ttf",
    "Black Ops One": "BlackOpsOne-Regular.ttf",
    "Saira Stencil One": "SairaStencilOne-Regular.ttf",
    "Oswald": "Oswald-Bold.ttf",
    "Special Elite": "SpecialElite-Regular.ttf",
    # Handschriften, vor allem für Unterschriften
    "Alex Brush": "AlexBrush-Regular.ttf",
    "Allura": "Allura-Regular.ttf",
    "Caveat": "Caveat-Bold.ttf",
    "Dancing Script": "DancingScript-Bold.ttf",
    "Herr Von Muellerhoff": "HerrVonMuellerhoff-Regular.ttf",
    "Homemade Apple": "HomemadeApple-Regular.ttf",
    "Mr Dafoe": "MrDafoe-Regular.ttf",
    "Mrs Saint Delafield": "MrsSaintDelafield-Regular.ttf",
    "Pinyon Script": "PinyonScript-Regular.ttf",
    "Sacramento": "Sacramento-Regular.ttf",
}
HANDWRITING = ["Great Vibes", *list(BUNDLED)[list(BUNDLED).index("Special Elite") + 1:]]
GENERAL = [n for n in BUNDLED if n == "Great Vibes" or n not in HANDWRITING]
_EXT = (".ttf", ".otf", ".ttc", ".otc")
_system = None


def standard(size):
    """Arial fett – bzw. eine ähnliche Schrift, die auf dem PC vorhanden ist."""
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, int(size))
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=int(size))
    except TypeError:
        return ImageFont.load_default()


def _registry_entries():
    """Windows: (Name, Datei) aller Schriften, für alle Benutzer und nur für den eigenen."""
    import winreg
    folder = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            key = winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
        except OSError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                name, value, _ = winreg.EnumValue(key, i)
                if isinstance(value, str):
                    yield name, os.path.join(folder, value)   # absolute Pfade bleiben absolut


def parse_registry(entries):
    """„Cambria & Cambria Math (TrueType)“ → zwei Schriften aus derselben .ttc-Datei."""
    out = {}
    for name, path in entries:
        if not path.lower().endswith(_EXT):
            continue
        name = name.rsplit(" (", 1)[0].strip()
        names = name.split(" & ") if path.lower().endswith(("ttc", "otc")) else [name]
        for i, n in enumerate(names):
            if n.strip():
                out.setdefault(n.strip(), (path, i))
    return out


def _fontconfig():
    out = {}
    text = subprocess.run(["fc-list", "--format", "%{fullname}|%{file}|%{index}\n"], capture_output=True, text=True,
                          timeout=10).stdout
    for line in text.splitlines():
        name, path, index = line.rsplit("|", 2)
        name = name.split(",")[0].strip()
        if name and path.lower().endswith(_EXT):
            out.setdefault(name, (path, int(index) & 0xffff))
    return out


def system_fonts():
    """{Name: (Datei, Nummer in der Datei)} der installierten Schriften, alphabetisch."""
    global _system
    if _system is None:
        try:
            found = parse_registry(_registry_entries()) if sys.platform.startswith("win") else _fontconfig()
        except (OSError, ValueError, subprocess.SubprocessError):
            found = {}
        _system = {k: found[k] for k in sorted(found, key=str.lower) if k not in BUNDLED and k != STANDARD}
    return _system


def available(name):
    return not name or name == STANDARD or name in BUNDLED or name in system_fonts()


def _covers(font, text):
    """Hat die Schrift alle Zeichen? Fehlende sehen aus wie ein sicher nicht belegtes Zeichen."""
    def look(ch):
        m = font.getmask(ch)
        return m.size, bytes(m)
    missing = look("\U0010fffe")
    return all(ch.isspace() or look(ch) != missing for ch in set(text))


def load(name, size, text=""):
    """Schrift laden. Fehlt sie oder eines der Zeichen von text, kommt die Standardschrift."""
    size = max(1, int(size))
    if name and name != STANDARD:
        path, index = (os.path.join(FONT_DIR, BUNDLED[name]), 0) if name in BUNDLED else \
            system_fonts().get(name, (None, 0))
        if path:
            try:
                font = ImageFont.truetype(path, size, index=index)
                if _covers(font, text):
                    return font
            except (OSError, ValueError):
                pass
    return standard(size)
