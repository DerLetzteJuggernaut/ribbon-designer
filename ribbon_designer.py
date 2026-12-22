"""Ribbon Designer – Ordensbänder und Bild-Ribbons für den Arma 3 Clan.

Start:  python ribbon_designer.py
Benötigt: Python 3.10+, Pillow (pip install pillow), optional sv-ttk für das moderne Design

Drei Arten von Einträgen:
  * Ordensband   – klassische Bandschnalle aus Streifen mit Sternen/Eichenlaub
  * Bild-Ribbon  – breites Abzeichen mit Rand, Kranz, Sternen, Symbol, Text, Stoff-Textur
  * Bild         – fertiges PNG (z. B. die Entwürfe im Ordner „vorlagen“)
"""
from __future__ import annotations

import copy
import json
import math
import os
import sys
import webbrowser
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox

from PIL import Image, ImageDraw, ImageFilter, ImageTk

import ribbon_render as R
import badge_render as B
import arma_export as A
import clipboard as CB
import i18n
import ki
import ki_dialog
from i18n import T

try:
    import sv_ttk  # modernes Windows-11-Design
except ImportError:  # läuft auch ohne, dann im Standard-Design
    sv_ttk = None

APP_TITLE = "Ribbon Designer"
CLAN_NAME = "EUDEF"
CLAN_URL = "https://portal.eudef.eu/"
CREDIT = f"Ursprünglich entwickelt für die {CLAN_NAME}"   # Metadaten (fest)
AUTHOR = "sir_calcifer"                                     # Ersteller (Discord-Name)
COPYRIGHT = f"© 2026 {AUTHOR}"


def credit():
    """Hinweis auf die EUDEF in der eingestellten Sprache."""
    return T("Ursprünglich entwickelt für die {clan}").format(clan=CLAN_NAME)


def made_by():
    """Copyright und Ersteller mit Discord-Namen."""
    return T("{copyright} · Erstellt von {author} (Discord)").format(copyright=COPYRIGHT, author=AUTHOR)


try:  # beim GitHub-Build erzeugt
    from build_info import BUILD
except ImportError:
    BUILD = "dev"
APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(APP_DIR, "vorlagen")
SETTINGS = os.path.join(os.path.expanduser("~"), ".ribbon_designer.json")
TYPE_LABEL = {"streifen": "Ordensband", "abzeichen": "Bild-Ribbon", "bild": "Bild"}
ELEMENT_TYPES = ("abzeichen", "streifen")   # Einträge mit Kranz, Sterne, Symbolen und Text
CELL_W, CELL_H = 440, 152
THUMB_W, THUMB_H = 96, 33
FONT = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"


# ======================================================== Rendering
def item_type(item):
    return item.get("type", "streifen")


ELEMENT_KEYS = ("wreath", "star", "symbol", "text", "extra_symbols")


def ribbon_item(it=None):
    """Ordensband mit allen Standardwerten – auch für Kranz, Sterne, Symbole und Text."""
    extra = {k: v for k, v in B.default_badge().items() if k.startswith(ELEMENT_KEYS) and k != "texture"}
    return B.upgrade({**extra, **R.default_ribbon(), **(it or {}), "type": "streifen"})


def render_only(item, keys, quality=2):
    """Nur die gewählten Elemente auf durchsichtigem Grund (zum Kopieren als Bild)."""
    fn = B.render_badge if item_type(item) == "abzeichen" else B.render_ribbon_full
    img = fn(item, quality, base_dir=APP_DIR, only=set(keys))
    bb = img.getchannel("A").getbbox()
    return img.crop(bb) if bb else img


SEARCH_DIRS: list[str] = []   # z. B. Ordner des geöffneten Projekts


def resolve(path):
    """Pfad eines Bildes finden – auch wenn das Projekt auf einen anderen PC kopiert wurde."""
    if not path:
        return ""
    full = path if os.path.isabs(path) else os.path.join(APP_DIR, path)
    if os.path.exists(full):
        return full
    for d in SEARCH_DIRS:
        cand = os.path.join(d, os.path.basename(path))
        if os.path.exists(cand):
            return cand
    return full


def save_png(img, path):
    """PNG speichern, mit Hinweis auf das Programm in den Metadaten."""
    from PIL import PngImagePlugin
    info = PngImagePlugin.PngInfo()
    info.add_text("Software", f"{APP_TITLE} – {CREDIT} ({CLAN_URL})")
    info.add_text("Copyright", f"Ribbon Designer {COPYRIGHT} (Discord: {AUTHOR})")
    img.save(path, pnginfo=info)


_CACHE: dict = {}


def render_item(item, quality=1, hits=None):
    """quality: 1 = Vorschau, höher = Export. hits: siehe badge_render.render_badge.
    Fertige Bilder werden zwischengespeichert, damit Leiste und Liste schnell bleiben."""
    key = (json.dumps(item, sort_keys=True), quality)
    if hits is None and key in _CACHE:
        return _CACHE[key].copy()
    img = _render_item(item, quality, hits)
    if len(_CACHE) > 150:
        _CACHE.clear()
    _CACHE[key] = img
    return img.copy()


def _render_item(item, quality, hits):
    t = item_type(item)
    if t == "abzeichen":
        return B.render_badge(item, scale=quality, base_dir=APP_DIR, hits=hits)
    if t == "bild":
        path = item.get("path", "")
        im = B.open_image(path if path.startswith("data:") else resolve(path))
        return im if im is not None else Image.new("RGBA", (CELL_W, CELL_H), (90, 0, 0, 255))
    return B.render_ribbon_full(item, scale=quality, base_dir=APP_DIR, hits=hits)


def rack_layout(n, per_row=3, cell_h=76, gap=2):
    """Positionen der Zellen einer Leiste: (Gesamtbreite, Gesamthöhe, [(x, y), …]).
    Unvollständige Reihe oben mittig, erstes Element = höchster Rang."""
    cell_w = int(cell_h * CELL_W / CELL_H)
    per_row = max(1, int(per_row))
    if n == 0:
        return cell_w, cell_h, []
    first = n % per_row or per_row
    rows = [first] + [per_row] * ((n - first) // per_row)
    W = per_row * cell_w + (per_row - 1) * gap
    H = len(rows) * cell_h + (len(rows) - 1) * gap
    pos, y = [], 0
    for cnt in rows:
        x = (W - (cnt * cell_w + (cnt - 1) * gap)) // 2
        for _ in range(cnt):
            pos.append((x, y))
            x += cell_w + gap
        y += cell_h + gap
    return W, H, pos


def render_rack(items, per_row=3, cell_h=76, gap=2, background=None):
    """Leiste aus beliebigen Einträgen, alle in gleicher Zellgröße."""
    cell_w = int(cell_h * CELL_W / CELL_H)
    q = max(1, min(3, round(cell_h / CELL_H + 0.49)))
    W, H, pos = rack_layout(len(items), per_row, cell_h, gap)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0) if background is None else background)
    for it, (x, y) in zip(items, pos):
        out.alpha_composite(render_item(it, q).resize((cell_w, cell_h), Image.LANCZOS), (x, y))
    return out


def checker(w, h, dark=True, size=12):
    a, b = ((44, 46, 52), (52, 54, 60)) if dark else ((236, 236, 240), (246, 246, 249))
    img = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(img)
    for y in range(0, h, size):
        for x in range((y // size) % 2 * size, w, size * 2):
            d.rectangle([x, y, x + size - 1, y + size - 1], fill=b)
    return img


# ======================================================== Bausteine
PALETTE = ["#003399", "#1c2f6b", "#ffffff", "#000000", "#d4af37", "#4b5320", "#2e6b3a",
           "#800020", "#c0392b", "#ff8000", "#5b2a86", "#8a8f98"]

PATTERNS = {
    "Einfarbig": [("#4b5320", 1)],
    "Rand + Mitte": [("#003399", 1), ("#ffffff", 4)],
    "Drei Streifen": [("#1c2f6b", 1), ("#ffffff", 1), ("#c0392b", 1)],
    "Fünf Streifen": [("#1c2f6b", 2), ("#ffffff", 1), ("#c0392b", 3), ("#ffffff", 1), ("#1c2f6b", 2)],
    "Mittelstreifen": [("#4b5320", 5), ("#d4af37", 1), ("#4b5320", 5)],
    "Feine Linien": [("#4b5320", 6), ("#d4af37", 1), ("#4b5320", 2), ("#d4af37", 1), ("#4b5320", 2),
                     ("#d4af37", 1), ("#4b5320", 6)],
}


class StripeList(ttk.Frame):
    """Streifen-Editor als Balken.
    Klicken = auswählen · Ziehen = verschieben · Kante ziehen = Breite ändern · Doppelklick = Farbe."""

    BAR_H = 56
    EDGE = 6

    def __init__(self, master, on_change, max_width=40):
        super().__init__(master)
        self.on_change = on_change
        self.stripes: list = []
        self.mirror_fn = lambda: False
        self.sel = 0
        self.drag = None
        self.bar = tk.Canvas(self, height=self.BAR_H, width=560, highlightthickness=0, cursor="hand2")
        self.bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.bar.bind("<Configure>", lambda e: self.redraw())
        self.bar.bind("<Button-1>", self._down)
        self.bar.bind("<B1-Motion>", self._motion)
        self.bar.bind("<ButtonRelease-1>", self._up)
        self.bar.bind("<Double-Button-1>", lambda e: self.pick())
        self.bar.bind("<Motion>", self._hover)
        ttk.Label(self, text=T("Klicken = auswählen · Ziehen = verschieben · Kante ziehen = Breite · "
                               "Doppelklick = Farbe"), style="Hint.TLabel").grid(row=1, column=0, columnspan=2,
                                                                                sticky="w", pady=(4, 8))
        # ausgewählter Streifen
        sel = ttk.Frame(self)
        sel.grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Label(sel, text=T("Ausgewählt")).pack(side="left", padx=(0, 8))
        self.swatch = tk.Label(sel, width=4, cursor="hand2", highlightthickness=1, highlightbackground="#888")
        self.swatch.pack(side="left", fill="y")
        self.swatch.bind("<Button-1>", lambda e: self.pick())
        self.hex = tk.StringVar()
        ent = ttk.Entry(sel, textvariable=self.hex, width=9)
        ent.pack(side="left", padx=6)
        ent.bind("<Return>", lambda e: self.set_hex())
        ent.bind("<FocusOut>", lambda e: self.set_hex())
        ttk.Label(sel, text=T("Breite")).pack(side="left", padx=(10, 4))
        self.width = tk.StringVar()
        sp = ttk.Spinbox(sel, from_=1, to=400, textvariable=self.width, width=5, command=self.set_width)
        sp.pack(side="left")
        sp.bind("<Return>", lambda e: self.set_width())
        sp.bind("<FocusOut>", lambda e: self.set_width())
        # Schnellfarben
        pal = ttk.Frame(self)
        pal.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(pal, text=T("Schnellfarben")).pack(side="left", padx=(0, 8))
        for c in PALETTE:
            l = tk.Label(pal, width=2, background=c, cursor="hand2", highlightthickness=1,
                         highlightbackground="#888")
            l.pack(side="left", padx=2)
            l.bind("<Button-1>", lambda e, c=c: self.set_color(c))
        # Aktionen
        act = ttk.Frame(self)
        act.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        for txt, cmd in ((T("＋ Links"), lambda: self.insert(0)), (T("＋ Rechts"), lambda: self.insert(1)),
                         ("◀", lambda: self.move(-1)), ("▶", lambda: self.move(1)),
                         (T("Löschen"), self.delete), (T("Gleich breit"), self.equalize)):
            ttk.Button(act, text=txt, command=cmd, width=len(txt) + 2 if len(txt) > 1 else 3)\
                .pack(side="left", padx=2)
        ttk.Label(act, text=T("Muster")).pack(side="left", padx=(14, 4))
        self.pattern = tk.StringVar(value="")
        cb = ttk.Combobox(act, textvariable=self.pattern, values=[T(p) for p in PATTERNS], state="readonly", width=15)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self.apply_pattern())

    # ---------------------------------------------------------- Daten
    def bind_list(self, stripes, mirror_fn=None):
        self.stripes = stripes
        if mirror_fn:
            self.mirror_fn = mirror_fn
        self.sel = min(self.sel, len(stripes) - 1)
        self.pattern.set("")
        self.refresh()

    def refresh(self):
        self.redraw()
        if self.stripes:
            st = self.stripes[self.sel]
            self.swatch.config(background=st["color"])
            self.hex.set(st["color"])
            self.width.set(str(st["width"]))

    def changed(self):
        self.refresh()
        self.on_change()

    # ---------------------------------------------------------- Zeichnen
    def _layout(self):
        """Pixelgrenzen der bearbeitbaren Streifen (+ gespiegelter Teil)."""
        W = max(self.bar.winfo_width(), 200)
        st = self.stripes
        mirrored = st[-2::-1] if self.mirror_fn() and len(st) > 1 else []
        total = sum(s["width"] for s in st) + sum(s["width"] for s in mirrored)
        scale = (W - 2) / max(total, 1)
        xs, x = [], 1.0
        for s in st:
            xs.append((x, x + s["width"] * scale))
            x += s["width"] * scale
        mx = []
        for s in mirrored:
            mx.append((x, x + s["width"] * scale, s["color"]))
            x += s["width"] * scale
        return xs, mx, scale

    def redraw(self):
        c = self.bar
        c.delete("all")
        if not self.stripes:
            return
        xs, mx, _ = self._layout()
        H = self.BAR_H
        for i, (a, b) in enumerate(xs):
            c.create_rectangle(a, 0, b, H, fill=self.stripes[i]["color"], outline="")
        for a, b, col in mx:
            c.create_rectangle(a, 8, b, H - 8, fill=col, outline="")
        if mx:
            a0, b1 = mx[0][0], mx[-1][1]
            c.create_line(a0, 0, a0, H, fill="#3b82f6", width=2, dash=(4, 3))
            t = c.create_text((a0 + b1) / 2, H / 2, text=T("gespiegelt (automatisch)"), fill="#ffffff",
                              font=(FONT, 8, "bold"))
            bb = c.bbox(t)
            r = c.create_rectangle(bb[0] - 6, bb[1] - 2, bb[2] + 6, bb[3] + 2, fill="#202226", outline="")
            c.tag_raise(t, r)
        for a, b in xs[1:]:
            c.create_line(a, 0, a, H, fill="#000000")
            c.create_line(a, H / 2 - 6, a, H / 2 + 6, fill="#ffffff", width=3)
        a, b = xs[self.sel]
        c.create_rectangle(a + 1, 1, b - 1, H - 1, outline="#3b82f6", width=3)
        c.create_rectangle(a + 4, 4, b - 4, H - 4, outline="#ffffff", width=1)

    # ---------------------------------------------------------- Maus
    def _hit(self, x):
        xs, _, _ = self._layout()
        for i in range(1, len(xs)):
            if abs(x - xs[i][0]) <= self.EDGE:
                return "edge", i
        for i, (a, b) in enumerate(xs):
            if a <= x < b:
                return "stripe", i
        return None, None

    def _hover(self, e):
        kind, _ = self._hit(e.x)
        self.bar.config(cursor="sb_h_double_arrow" if kind == "edge" else "hand2")

    def _normalize(self):
        tot = sum(s["width"] for s in self.stripes)
        if tot < 120:
            f = max(1, round(120 / tot))
            for s in self.stripes:
                s["width"] *= f

    def _down(self, e):
        kind, i = self._hit(e.x)
        if kind == "edge":
            self._normalize()
            self.drag = ("edge", i, self.stripes[i - 1]["width"] + self.stripes[i]["width"])
        elif kind == "stripe":
            self.sel = i
            self.drag = ("move", i, e.x)
            self.refresh()

    def _motion(self, e):
        if not self.drag:
            return
        xs, _, scale = self._layout()
        if self.drag[0] == "edge":
            _, i, pair = self.drag
            left = xs[i - 1][0]
            w = int(round((e.x - left) / scale))
            w = max(1, min(pair - 1, w))
            self.stripes[i - 1]["width"] = w
            self.stripes[i]["width"] = pair - w
            self.sel = i - 1
            self.refresh()
            self.on_change()
        else:
            i = self.sel
            if i > 0 and e.x < (xs[i - 1][0] + xs[i - 1][1]) / 2:
                self._swap(i, i - 1)
            elif i < len(xs) - 1 and e.x > (xs[i + 1][0] + xs[i + 1][1]) / 2:
                self._swap(i, i + 1)

    def _up(self, e):
        self.drag = None

    def _swap(self, i, j):
        self.stripes[i], self.stripes[j] = self.stripes[j], self.stripes[i]
        self.sel = j
        self.changed()

    # ---------------------------------------------------------- Aktionen
    def pick(self):
        if not self.stripes:
            return
        c = colorchooser.askcolor(color=self.stripes[self.sel]["color"], title=T("Streifenfarbe wählen"))
        if c and c[1]:
            self.set_color(c[1])

    def set_color(self, col):
        if self.stripes:
            self.stripes[self.sel]["color"] = col.lower()
            self.changed()

    def set_hex(self):
        v = self.hex.get().strip()
        if not v.startswith("#"):
            v = "#" + v
        try:
            if len(v) == 7:
                int(v[1:], 16)
                if v.lower() != self.stripes[self.sel]["color"]:
                    self.set_color(v)
        except ValueError:
            pass

    def set_width(self):
        try:
            v = max(1, int(float(self.width.get())))
        except ValueError:
            return
        if self.stripes and v != self.stripes[self.sel]["width"]:
            self.stripes[self.sel]["width"] = v
            self.changed()

    def insert(self, side):
        if len(self.stripes) >= 20:
            return
        cur = self.stripes[self.sel]
        new = {"color": "#ffffff" if cur["color"] != "#ffffff" else "#000000", "width": cur["width"]}
        pos = self.sel + side
        self.stripes.insert(pos, new)
        self.sel = pos
        self.changed()

    def move(self, d):
        j = self.sel + d
        if 0 <= j < len(self.stripes):
            self._swap(self.sel, j)

    def delete(self):
        if len(self.stripes) > 1:
            self.stripes.pop(self.sel)
            self.sel = max(0, self.sel - 1)
            self.changed()

    def equalize(self):
        for s in self.stripes:
            s["width"] = 1
        self.changed()

    def apply_pattern(self):
        pat = next((v for k, v in PATTERNS.items() if T(k) == self.pattern.get()), None)
        if not pat:
            return
        self.stripes[:] = [{"color": c, "width": w} for c, w in pat]
        self.sel = 0
        self.changed()


class Form:
    """Bindet Eingabefelder an Schlüssel eines Dicts."""

    def __init__(self, on_change):
        self.on_change = on_change
        self.fields = {}
        self.maps = {}
        self.item = None
        self.loading = False

    def add(self, parent, row, key, label, kind, **o):
        ttk.Label(parent, text=T(label)).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 14))
        if kind == "combo":
            var = tk.StringVar()
            # angezeigt wird die Übersetzung, gespeichert der interne (deutsche) Wert
            self.maps[key] = {T(v): v for v in o["values"]}
            w = ttk.Combobox(parent, textvariable=var, values=list(self.maps[key]), state="readonly",
                             width=o.get("width", 20))
        elif kind == "int":
            var = tk.StringVar()
            w = ttk.Spinbox(parent, from_=o.get("lo", 0), to=o.get("hi", 100), increment=o.get("step", 1),
                            textvariable=var, width=7)
        elif kind == "float":
            var = tk.DoubleVar()
            w = ttk.Frame(parent)
            ttk.Scale(w, from_=o.get("lo", 0), to=o.get("hi", 1), variable=var, length=180).pack(side="left")
            val = ttk.Label(w, width=5)
            val.pack(side="left", padx=6)
            var.trace_add("write", lambda *_, v=var, l=val: l.config(text=f"{v.get():.2f}"))
        elif kind == "bool":
            var = tk.BooleanVar()
            style = "Switch.TCheckbutton" if sv_ttk else "TCheckbutton"
            w = ttk.Checkbutton(parent, variable=var, style=style)
        elif kind == "color":
            var = tk.StringVar()
            w = ttk.Frame(parent)
            sw = tk.Label(w, width=3, cursor="hand2", highlightthickness=1, highlightbackground="#888")
            sw.pack(side="left", fill="y")
            ttk.Entry(w, textvariable=var, width=9).pack(side="left", padx=6)

            def pick(v=var):
                c = colorchooser.askcolor(color=v.get() or "#ffffff")
                if c and c[1]:
                    v.set(c[1])
            sw.bind("<Button-1>", lambda e: pick())

            def upd(*_, v=var, s=sw):
                val = v.get()
                if len(val) == 7 and val.startswith("#"):
                    try:
                        s.config(background=val)
                    except tk.TclError:
                        pass
            var.trace_add("write", upd)
        elif kind == "file":
            var = tk.StringVar()
            w = ttk.Frame(parent)
            ttk.Entry(w, textvariable=var, width=26).pack(side="left")

            def browse(v=var):
                p = filedialog.askopenfilename(filetypes=[(T("Bilder"), "*.png *.jpg *.jpeg *.gif *.bmp *.webp")])
                if p:
                    v.set(p)
            ttk.Button(w, text=T("Durchsuchen …"), command=browse).pack(side="left", padx=6)
        else:
            var = tk.StringVar()
            w = ttk.Entry(parent, textvariable=var, width=o.get("width", 24))
        w.grid(row=row, column=1, sticky="w", pady=5)
        var.trace_add("write", lambda *_: self._changed())
        self.fields[key] = (var, kind)

    def load(self, item):
        self.item = item
        self.loading = True
        for key, (var, kind) in self.fields.items():
            v = item.get(key)
            if v is None:
                continue
            if kind == "file" and str(v).startswith("data:"):
                v = T("(eingefügtes Bild)")
            try:
                var.set(T(v) if kind == "combo" else v)
            except tk.TclError:
                pass
        self.loading = False

    def _changed(self):
        if self.loading or self.item is None:
            return
        for key, (var, kind) in self.fields.items():
            try:
                v = var.get()
            except (tk.TclError, ValueError):
                continue
            if kind == "int":
                try:
                    v = float(v)
                    v = int(v) if v == int(v) else v
                except ValueError:
                    continue
            elif kind == "float":
                v = round(float(v), 2)
            elif kind == "bool":
                v = bool(v)
            elif kind == "color" and not (len(v) == 7 and v.startswith("#")):
                continue
            elif kind == "combo":
                v = self.maps[key].get(v, v)
            elif kind == "file" and v == T("(eingefügtes Bild)"):
                continue   # eingebettetes Bild unverändert lassen
            self.item[key] = v
        self.on_change()


def section(parent, title):
    """Karte mit Überschrift."""
    f = ttk.Frame(parent, padding=(4, 4))
    ttk.Label(f, text=T(title), style="Section.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
    body = ttk.Frame(f)
    body.grid(row=1, column=0, columnspan=2, sticky="nw")
    return f, body


def tab(nb, title):
    fr = ttk.Frame(nb, padding=16)
    nb.add(fr, text=T(title))
    return fr


# ======================================================== Editoren
class ElementTabs:
    """Reiter für Kranz, Sterne, Symbol, weitere Symbole und Text – gemeinsam für Bild-Ribbon und Ordensband."""

    def _build_element_tabs(self, nb, f):
        k = tab(nb, "  Kranz  ")
        f.add(k, 0, "wreath", "Kranz anzeigen", "bool")
        f.add(k, 1, "wreath_style", "Form", "combo", values=B.WREATH_STYLES)
        f.add(k, 2, "wreath_metal", "Metall", "combo", values=list(B.METALS))
        f.add(k, 3, "wreath_size", "Größe", "float", lo=0.5, hi=1.3)
        f.add(k, 4, "wreath_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(k, 5, "wreath_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)
        f.add(k, 6, "wreath_rot", "Drehung (°)", "int", lo=-180, hi=180, step=5)

        s = tab(nb, "  Sterne  ")
        f.add(s, 0, "stars", "Anzahl", "int", lo=0, hi=16)
        f.add(s, 1, "star_layout", "Anordnung", "combo", values=B.STAR_LAYOUTS)
        f.add(s, 2, "star_metal", "Metall", "combo", values=list(B.METALS))
        f.add(s, 3, "star_size", "Größe", "float", lo=0.4, hi=1.6)
        f.add(s, 4, "star_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(s, 5, "star_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)
        f.add(s, 6, "star_rot", "Drehung (°)", "int", lo=-180, hi=180, step=5)

        y = tab(nb, "  Symbol  ")
        f.add(y, 0, "symbol", "Art", "combo", values=B.SYMBOLS)
        f.add(y, 1, "symbol_arrangement", "Anordnung", "combo", values=B.SYMBOL_ARRANGEMENTS)
        f.add(y, 2, "symbol2", "Zweites Symbol", "combo", values=B.SYMBOL2)
        f.add(y, 3, "symbol_file", "Eigenes Bild", "file")
        f.add(y, 4, "symbol_tint", "Metall / Einfärben", "combo", values=B.TINTS)
        f.add(y, 5, "symbol_size", "Größe", "float", lo=0.2, hi=1.6)
        f.add(y, 6, "symbol_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(y, 7, "symbol_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)
        f.add(y, 8, "symbol_rot", "Drehung (°)", "int", lo=-180, hi=180, step=5)
        fl = ttk.Frame(y)   # beide Schalter in einer Zeile, damit der Reiter nicht zu hoch wird
        fl.grid(row=9, column=0, columnspan=2, sticky="w")
        for col, (key, label) in enumerate((("symbol_flip_h", "Waagerecht spiegeln"),
                                            ("symbol_flip_v", "Senkrecht spiegeln"))):
            sub = ttk.Frame(fl)
            sub.grid(row=0, column=col, sticky="w", padx=(0, 26))
            f.add(sub, 0, key, label, "bool")

        t = tab(nb, "  Text  ")
        f.add(t, 0, "text", "Text", "text")
        f.add(t, 1, "text_color", "Farbe", "color")
        f.add(t, 2, "text_size", "Größe", "float", lo=0.4, hi=2.5)
        f.add(t, 3, "text_pos", "Position", "combo", values=B.TEXT_POS)
        f.add(t, 4, "text_plate", "Hintergrund", "combo", values=B.TEXT_PLATES)
        f.add(t, 5, "text_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(t, 6, "text_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)
        f.add(t, 7, "text_rot", "Drehung (°)", "int", lo=-180, hi=180, step=5)

        self._build_extras(tab(nb, "  Weitere Symbole  "))

    def _load_elements(self, item):
        self.item = item
        item.setdefault("extra_symbols", [])
        self.show_extra(min(getattr(self, "_extra_i", 0), len(item["extra_symbols"]) - 1))

    # ---------------------------------------------------------- weitere Symbole
    @staticmethod
    def extra_label(i):
        """Anzeigename eines Zusatzsymbols – das Hauptsymbol ist „Symbol“, danach „Symbol 2“, „Symbol 3“ …"""
        return f"{T('Symbol')} {i + 2}"

    def _build_extras(self, e):
        top = ttk.Frame(e)
        top.grid(row=0, column=0, columnspan=2, sticky="w")
        self.var_extra = tk.StringVar()
        self.cb_extra = ttk.Combobox(top, textvariable=self.var_extra, state="readonly", width=32)
        self.cb_extra.pack(side="left")
        self.cb_extra.bind("<<ComboboxSelected>>", lambda ev: self.show_extra(self.cb_extra.current()))
        acc = "Accent.TButton" if sv_ttk else "TButton"
        ttk.Button(top, text=T("＋ Symbol hinzufügen"), style=acc, command=self.add_extra).pack(side="left", padx=(10, 4))
        ttk.Button(top, text=T("⧉  Kopieren"), command=self.copy_extra).pack(side="left", padx=4)
        ttk.Button(top, text=T("🗑  Löschen"), command=self.remove_extra).pack(side="left", padx=4)
        self.extra_hint = ttk.Label(e, text="", style="Hint.TLabel")
        self.extra_hint.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 6))
        self.extra_body = body = ttk.Frame(e)
        body.grid(row=2, column=0, columnspan=2, sticky="nw")
        self.xform = x = Form(self._extra_changed)
        left, right = ttk.Frame(body), ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nw", padx=(0, 36))
        right.grid(row=0, column=1, sticky="nw")
        x.add(left, 0, "symbol", "Art", "combo", values=[v for v in B.SYMBOLS if v != "Keins"])
        x.add(left, 1, "arrangement", "Anordnung", "combo", values=B.SYMBOL_ARRANGEMENTS)
        x.add(left, 2, "symbol2", "Zweites Symbol", "combo", values=B.SYMBOL2)
        x.add(left, 3, "file", "Eigenes Bild", "file")
        x.add(left, 4, "tint", "Metall / Einfärben", "combo", values=B.TINTS)
        x.add(right, 0, "size", "Größe", "float", lo=0.2, hi=1.6)
        x.add(right, 1, "x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        x.add(right, 2, "y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)
        x.add(right, 3, "rot", "Drehung (°)", "int", lo=-180, hi=180, step=5)
        x.add(right, 4, "flip_h", "Waagerecht spiegeln", "bool")
        x.add(right, 5, "flip_v", "Senkrecht spiegeln", "bool")

    def _extras(self):
        return self.item.setdefault("extra_symbols", []) if self.item is not None else []

    def _refresh_extra_list(self):
        ex = self._extras()
        self.cb_extra.config(values=[f"{self.extra_label(j)}  ·  {T(d.get('symbol', ''))}" for j, d in enumerate(ex)])
        if ex:
            self.cb_extra.current(min(self._extra_i, len(ex) - 1))

    def show_extra(self, i):
        """Zusatzsymbol i zum Bearbeiten anzeigen (i = -1: keins vorhanden)."""
        ex = self._extras()
        self._extra_i = max(0, i)
        self._refresh_extra_list()
        if not ex:
            self._extra_i = 0
            self.var_extra.set("")
            self.xform.item = None
            self.extra_body.grid_remove()
            self.extra_hint.config(text=T("Noch keine weiteren Symbole. Mit „＋ Symbol hinzufügen“ beliebig viele "
                                          "Symbole einzeln hinzufügen – jedes mit eigener Art, Farbe, Größe, Lage "
                                          "und Drehung."))
            return
        i = max(0, min(i, len(ex) - 1))
        self._extra_i = i
        self.cb_extra.current(i)
        self.extra_body.grid()
        self.extra_hint.config(text=T("Jedes Symbol lässt sich auch in der Vorschau einzeln anfassen, "
                                      "verschieben und drehen."))
        self.xform.load(ex[i])

    def _extra_changed(self):
        if self.item is not None:
            self._refresh_extra_list()   # Bezeichnung in der Auswahlliste aktualisieren
            self.on_change()

    def add_extra(self, template=None):
        if self.item is None:
            return
        ex = self._extras()
        ex.append(copy.deepcopy(template) if template else B.default_extra(len(ex)))
        self.show_extra(len(ex) - 1)
        self.on_change()

    def copy_extra(self):
        ex = self._extras()
        if ex:
            new = copy.deepcopy(ex[self._extra_i])
            new["x"] = max(-200, min(200, int(new.get("x", 0)) + 24))
            self.add_extra(new)

    def remove_extra(self):
        ex = self._extras()
        if ex:
            ex.pop(self._extra_i)
            self.show_extra(self._extra_i - 1 if self._extra_i >= len(ex) else self._extra_i)
            self.on_change()


class StripeEditor(ElementTabs, ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master)
        self.on_change = on_change
        self.item = None
        self.nb = nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        t1 = tab(nb, "  Streifen  ")
        ttk.Label(t1, text=T("Von links nach rechts. Mit „Spiegeln“ gibst du nur die linke Hälfte ein, "
                             "der letzte Streifen ist dann die Mitte."), style="Hint.TLabel").pack(anchor="w", pady=(0, 8))
        self.stripes = StripeList(t1, on_change, max_width=20)
        self.stripes.pack(fill="x")
        self.mirror = tk.BooleanVar()
        ttk.Checkbutton(t1, text=T("Spiegeln"), variable=self.mirror, command=self._mirror,
                        style="Switch.TCheckbutton" if sv_ttk else "TCheckbutton").pack(anchor="w", pady=8)
        t2 = tab(nb, "  Auflagen  ")
        self.form = Form(on_change)
        self.form.add(t2, 0, "device", "Auflage", "combo", values=R.DEVICE_TYPES)
        self.form.add(t2, 1, "count", "Anzahl", "int", lo=1, hi=5)
        self.form.add(t2, 2, "metal", "Metall", "combo", values=list(R.METALS))
        self.form.add(t2, 3, "frame", "Rahmen", "combo", values=R.FRAME_TYPES)
        # dieselben Elemente wie beim Bild-Ribbon
        self._build_element_tabs(nb, self.form)
        t3 = tab(nb, "  Textur  ")
        self.form.add(t3, 0, "texture", "Stoff", "combo", values=R.TEXTURES)
        self.form.add(t3, 1, "shine", "Glanz / Stärke", "float")

    def _mirror(self):
        if self.item is not None:
            self.item["mirror"] = bool(self.mirror.get())
            self.stripes.redraw()
            self.on_change()

    def load(self, item):
        self.item = item
        self.mirror.set(item.get("mirror", True))
        self.stripes.bind_list(item["stripes"], lambda: bool(item.get("mirror", True)))
        self.form.item = None
        self.form.load(item)
        self._load_elements(item)


class BadgeEditor(ElementTabs, ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master)
        self.on_change = on_change
        self.item = None
        self.form = f = Form(lambda: (self.stripes.redraw(), on_change()))
        self.nb = nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        g = tab(nb, "  Grund  ")
        self.stripes = StripeList(g, None)
        self.stripes.on_change = on_change
        self.stripes.grid(row=0, column=0, sticky="ew")
        g.columnconfigure(0, weight=1)
        opts = ttk.Frame(g)
        opts.grid(row=1, column=0, sticky="w", pady=(14, 0))
        for i, (key, label, kind, kw) in enumerate((
                ("bg_vertical", "Senkrecht", "bool", {}),
                ("bg_mirror", "Spiegeln", "bool", {}),
                ("bg_effect", "Effekt", "combo", {"values": B.BG_EFFECTS, "width": 17}),
                ("bg_vignette", "Abdunklung", "float", {}))):
            sub = ttk.Frame(opts)
            sub.grid(row=0, column=i, padx=(0, 26), sticky="w")
            f.add(sub, 0, key, label, kind, **kw)

        r = tab(nb, "  Rand  ")
        f.add(r, 0, "edge_color", "Farbe", "color")
        f.add(r, 1, "edge_width", "Breite (% je Seite)", "int", lo=0, hi=20)
        f.add(r, 2, "edge_black", "Schwarze Linie", "bool")
        f.add(r, 3, "edge_gold", "Goldene Linie", "bool")
        f.add(r, 4, "gold_bars", "Goldleisten oben/unten", "bool")

        self._build_element_tabs(nb, f)


        x = tab(nb, "  Textur  ")
        f.add(x, 0, "texture", "Stoff", "combo", values=B.TEXTURES)
        f.add(x, 1, "fabric", "Stärke", "float")
        ttk.Label(x, text=T("Seide = feine Rippen wie echte Bänder · Grosgrain = grobe Rippen · Satin = glatt "
                            "mit Glanz\nSamt = weich und matt · Leinen = Kreuzgewebe · Köper = diagonale Bindung · "
                            "Glatt = ohne Struktur"), style="Hint.TLabel").grid(row=2, column=0, columnspan=2,
                                                                              sticky="w", pady=(12, 0))

    def load(self, item):
        self.item = item
        self.form.item = None
        self.stripes.bind_list(item["bg_stripes"], lambda: bool(item.get("bg_mirror", False)))
        self.form.load(item)
        self._load_elements(item)



class ImageEditor(ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master, padding=16)
        self.on_change = on_change
        self.item = None
        ttk.Label(self, text=T("Fertiges Bild"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(self, text=T("Wird in der Leiste auf Ribbon-Größe gebracht und unverändert exportiert."),
                  style="Hint.TLabel").pack(anchor="w", pady=(2, 10))
        self.path = ttk.Label(self, text="")
        self.path.pack(anchor="w", pady=6)
        ttk.Button(self, text=T("Anderes Bild wählen …"), command=self.choose).pack(anchor="w")

    def load(self, item):
        self.item = item
        path = item.get("path", "")
        self.path.config(text=T("(eingefügtes Bild)") if path.startswith("data:") else path)

    def choose(self):
        p = filedialog.askopenfilename(filetypes=[(T("Bilder"), "*.png *.jpg *.jpeg")])
        if p and self.item is not None:
            self.item["path"] = p
            self.path.config(text=p)
            self.on_change()


# ======================================================== Hauptfenster
class RibbonDesigner(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = self._load_settings()
        i18n.set_lang(self.settings.get("lang") or i18n.system_lang())
        self.title(f"{APP_TITLE} – {credit()}")
        self.geometry("1440x900")
        self.minsize(1100, 720)
        self.dark = self.settings.get("dark", True)
        self.ki_server = ki.Server()   # startet erst beim ersten KI-Entwurf
        self.ki_window = None
        self._apply_theme()
        self._set_icon()
        presets = B.presets()
        self.items: list[dict] = [self._localized(presets[n]) for n in
                                  ("Stunden 1000", "Kampfsanitäter", "Hervorragende Dienste", "Kampagne")]
        self.current = 0
        self.project_path = None
        self._job = None
        self._thumb_job = None
        self._loading_name = False
        self._thumbs = {}
        self._hits = {}          # Umrisse der Elemente in der Vorschau (Grund-Einheiten)
        self._pv = None          # Abbildung Vorschau: (x0, y0, Pixel je Einheit) bzw. Leisten-Zellen
        self._drag = None
        self._sel: list[str] = []   # in der Vorschau ausgewählte Elemente (Strg+Klick = mehrere)
        self._tree_from = None
        self._bg_key, self._bg = None, None
        self.dirty = False
        self._undo, self._redo, self._undo_job = [], [], None
        self._last_state = self._state()
        self._build_ui()
        self._refresh_list()
        self._select(0)
        for seq, fn in (("<Control-s>", lambda: self.save_project()), ("<Control-o>", self.open_project),
                        ("<Control-n>", self.new_project), ("<Control-z>", self.undo), ("<Control-y>", self.redo),
                        ("<Control-d>", self.duplicate), ("<Control-e>", self.export_current)):
            self.bind_all(seq, lambda e, fn=fn: (fn(), "break")[1])
        # Strg+C / Strg+V – in Eingabefeldern bleibt das normale Kopieren/Einfügen von Text
        for seq, fn in (("<Control-c>", self.copy), ("<Control-C>", self.copy),
                        ("<Control-v>", self.paste), ("<Control-V>", self.paste)):
            self.bind_all(seq, lambda e, fn=fn: self._clip_key(fn))
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------ Design
    def _load_settings(self):
        try:
            with open(SETTINGS, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {}

    def _save_settings(self):
        try:
            with open(SETTINGS, "w", encoding="utf-8") as fh:
                self.settings.update(dark=self.dark, lang=i18n.LANG)
                json.dump(self.settings, fh, ensure_ascii=False)
        except OSError:
            pass

    def _apply_theme(self):
        style = ttk.Style(self)
        if sv_ttk:
            sv_ttk.set_theme("dark" if self.dark else "light")
        elif "vista" in style.theme_names():
            style.theme_use("vista")
        fg_hint = "#9aa0a6" if self.dark else "#6b6f76"
        style.configure("Title.TLabel", font=(FONT, 16, "bold"))
        style.configure("Sub.TLabel", font=(FONT, 9), foreground=fg_hint)
        style.configure("Section.TLabel", font=(FONT, 11, "bold"))
        style.configure("Hint.TLabel", font=(FONT, 9), foreground=fg_hint)
        style.configure("Treeview", rowheight=THUMB_H + 12)
        style.configure("Link.TLabel", font=(FONT, 9, "bold"), foreground="#57c8ff" if self.dark else "#0063b1")
        if hasattr(self, "canvas"):
            self.update_preview()

    def toggle_theme(self):
        self.dark = not self.dark
        self._apply_theme()
        self._save_settings()
        self.theme_btn.config(text=T("☀  Hell") if self.dark else T("☾  Dunkel"))

    def set_language(self, code):
        """Sprache umschalten und die Oberfläche neu aufbauen (Projekt bleibt erhalten)."""
        if code == i18n.LANG:
            return
        i18n.set_lang(code)
        self._save_settings()
        view = self.var_view.get() if hasattr(self, "var_view") else "Einzeln"
        for w in self.winfo_children():
            w.destroy()
        self._thumbs.clear()
        self._bg_key = None
        self._build_ui()
        self.var_view.set(view)
        self._refresh_list()
        self._select(self.current)
        self._update_title()
        self.after(150, self.update_preview)

    @staticmethod
    def _localized(it):
        """Kopie einer Vorlage mit Namen in der eingestellten Sprache."""
        it = copy.deepcopy(it)
        if it.get("name"):
            it["name"] = T(it["name"])
        return it

    def _set_icon(self):
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        B._draw_star(img, 32, 33, 28, "Gold", 2)
        self._icon = ImageTk.PhotoImage(img)
        self.iconphoto(True, self._icon)

    # ------------------------------------------------------ UI
    def _menu(self, parent, text):
        mb = ttk.Menubutton(parent, text=text)
        m = tk.Menu(mb, tearoff=False)
        mb["menu"] = m
        return mb, m

    def _build_ui(self):
        # Kopfzeile
        head = ttk.Frame(self, padding=(16, 12, 16, 8))
        head.pack(fill="x")
        ttk.Label(head, text="★  Ribbon Designer", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text="   " + T("Ordensbänder und Bild-Ribbons für Clans und Einheiten"),
                  style="Sub.TLabel").pack(side="left")
        self.theme_btn = ttk.Button(head, text=T("☀  Hell") if self.dark else T("☾  Dunkel"),
                                    command=self.toggle_theme)
        self.theme_btn.pack(side="right")
        # Sprache: Deutsch / English
        self.var_lang = tk.StringVar(value=i18n.LANGS[i18n.LANG])
        lang = ttk.Combobox(head, textvariable=self.var_lang, values=list(i18n.LANGS.values()), state="readonly",
                            width=9)
        lang.pack(side="right", padx=(0, 8))
        lang.bind("<<ComboboxSelected>>", lambda e: self.after_idle(lambda: self.set_language(
            next(c for c, n in i18n.LANGS.items() if n == self.var_lang.get()))))
        ttk.Label(head, text="🌐").pack(side="right", padx=(0, 4))
        # Hinweis auf die EUDEF – gut sichtbar, anklickbar
        badge = tk.Label(head, text=f"  ★  {credit()}  ·  portal.eudef.eu  ↗  ", cursor="hand2",
                         font=(FONT, 10, "bold"), fg="#1b1b1b", bg="#d4af37", padx=6, pady=4)
        badge.pack(side="right", padx=(0, 14))
        badge.bind("<Button-1>", lambda e: webbrowser.open(CLAN_URL))

        bar = ttk.Frame(self, padding=(16, 0, 16, 8))
        bar.pack(fill="x")
        mb, mn = self._menu(bar, T("＋  Neu"))
        mn.add_command(label=T("Bild-Ribbon"), command=lambda: self.add_item(self._localized(B.default_badge())))
        mn.add_command(label=T("Ordensband"), command=lambda: self.add_item(
            self._localized(ribbon_item())))
        mn.add_separator()
        mn.add_command(label=T("Bild importieren …"), command=self.import_image)
        mb.pack(side="left")

        mb, mt = self._menu(bar, T("▦  Vorlagen"))
        m_b = tk.Menu(mt, tearoff=False)
        for name, it in B.presets().items():
            m_b.add_command(label=T(name), command=lambda it=it: self.add_item(self._localized(it)))
        mt.add_cascade(label=T("Bild-Ribbons (bearbeitbar)"), menu=m_b)
        m_s = tk.Menu(mt, tearoff=False)
        for name, it in R.PRESETS.items():
            m_s.add_command(label=T(name), command=lambda it=it: self.add_item(
                self._localized({"type": "streifen", **it})))
        mt.add_cascade(label=T("Ordensbänder (bearbeitbar)"), menu=m_s)
        m_i = tk.Menu(mt, tearoff=False)
        if os.path.isdir(TEMPLATE_DIR):
            files = sorted(f for f in os.listdir(TEMPLATE_DIR) if f.lower().endswith(".png"))
            for i, fn in enumerate(files):
                label = (fn[:-4].replace("Ribbon_", "").replace("_Stoff", "").replace("_", " ")
                         .replace("ae", "ä").replace("ue", "ü").replace("Schaedel", "Schädel"))
                # lange Liste in Spalten umbrechen, damit sie auf den Bildschirm passt
                m_i.add_command(label=label, columnbreak=(i > 0 and i % 24 == 0),
                                command=lambda fn=fn, label=label: self.add_item(
                                    {"type": "bild", "name": label, "path": os.path.join("vorlagen", fn)}))
        mt.add_cascade(label=T("Fertige Entwürfe (Bilder)"), menu=m_i)
        mb.pack(side="left", padx=6)

        ttk.Button(bar, text=T("✨  KI-Entwurf"), command=self.open_ki).pack(side="left", padx=(0, 6))

        mb, mp = self._menu(bar, T("🗀  Projekt"))
        mp.add_command(label=T("Neues Projekt"), command=self.new_project, accelerator=T("Strg+N"))
        mp.add_command(label=T("Öffnen …"), command=self.open_project, accelerator=T("Strg+O"))
        mp.add_command(label=T("Speichern"), command=self.save_project, accelerator=T("Strg+S"))
        mp.add_command(label=T("Speichern unter …"), command=lambda: self.save_project(True))
        mp.add_separator()
        mp.add_command(label=T("Rückgängig"), command=self.undo, accelerator=T("Strg+Z"))
        mp.add_command(label=T("Wiederholen"), command=self.redo, accelerator=T("Strg+Y"))
        mp.add_separator()
        mp.add_command(label=T("{clan}-Portal öffnen").format(clan=CLAN_NAME), command=lambda: webbrowser.open(CLAN_URL))
        mp.add_command(label=T("Über Ribbon Designer …"), command=self.about)
        mb.pack(side="left")

        acc = "Accent.TButton" if sv_ttk else "TButton"
        ttk.Button(bar, text=T("⤓  Leiste exportieren"), style=acc, command=self.export_rack).pack(side="right")
        mb, me = self._menu(bar, T("⤓  Export"))
        me.add_command(label=T("Aktuellen Eintrag als PNG …"), command=self.export_current)
        me.add_command(label=T("Alle Einträge einzeln als PNG …"), command=self.export_all)
        me.add_command(label=T("Ribbon-Leiste als PNG …"), command=self.export_rack)
        me.add_separator()
        me.add_command(label=T("Für Arma 3 / Arma Reforger / Arma 4 …"), command=self.export_arma)
        mb.pack(side="right", padx=6)
        self.var_cell = tk.StringVar(value="76")
        ttk.Combobox(bar, textvariable=self.var_cell, width=5, values=["32", "48", "76", "152", "304"])\
            .pack(side="right", padx=(0, 12))
        ttk.Label(bar, text=T("Leiste: Höhe je Ribbon (px)")).pack(side="right", padx=(16, 6))
        self.var_q = tk.StringVar(value="3x (1320×456)")
        ttk.Combobox(bar, textvariable=self.var_q, state="readonly", width=14,
                     values=["1x (440×152)", "2x (880×304)", "3x (1320×456)"]).pack(side="right")
        ttk.Label(bar, text=T("Exportgröße")).pack(side="right", padx=6)

        ttk.Separator(self).pack(fill="x")
        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True)

        # Seitenleiste
        side = ttk.Frame(body, padding=(12, 12, 6, 12))
        body.add(side, weight=0)
        ttk.Label(side, text=T("Einträge"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(side, text=T("Reihenfolge = Rang in der Leiste"), style="Hint.TLabel").pack(anchor="w", pady=(0, 8))
        tv_fr = ttk.Frame(side)
        tv_fr.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tv_fr, columns=("typ",), show="tree", selectmode="browse", height=12)
        self.tree.column("#0", width=300)
        self.tree.column("typ", width=0, stretch=False)
        sb = ttk.Scrollbar(tv_fr, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
        self.tree.bind("<ButtonPress-1>", self._tree_down, add="+")
        self.tree.bind("<B1-Motion>", self._tree_drag, add="+")
        self.tree.bind("<ButtonRelease-1>", self._tree_up, add="+")
        ttk.Label(side, text=T("Name")).pack(anchor="w", pady=(10, 2))
        self.var_name = tk.StringVar()
        ttk.Entry(side, textvariable=self.var_name).pack(fill="x")
        self.var_name.trace_add("write", lambda *_: self._rename())
        btns = ttk.Frame(side)
        btns.pack(fill="x", pady=(10, 0))
        for i, (txt, cmd) in enumerate([(T("↑  Hoch"), lambda: self.move(-1)), (T("↓  Runter"), lambda: self.move(1)),
                                        (T("⧉  Kopieren"), self.duplicate), (T("🗑  Löschen"), self.delete)]):
            ttk.Button(btns, text=txt, command=cmd).grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3)
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        # Hauptbereich: Vorschau oben, Editor unten
        main = ttk.Frame(body, padding=(6, 12, 12, 12))
        body.add(main, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        top = ttk.Frame(main)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(top, text=T("Vorschau"), style="Section.TLabel").pack(side="left")
        self.var_view = tk.StringVar(value="Einzeln")
        seg = ttk.Frame(top)
        seg.pack(side="right")
        for txt, val in ((T("Aktueller Eintrag"), "Einzeln"), (T("Ribbon-Leiste"), "Leiste")):
            ttk.Radiobutton(seg, text=txt, value=val, variable=self.var_view, command=self.update_preview,
                            style="Toggle.TButton" if sv_ttk else "TRadiobutton").pack(side="left", padx=2)
        self.var_per_row = tk.IntVar(value=3)
        ttk.Spinbox(top, from_=1, to=8, textvariable=self.var_per_row, width=4,
                    command=self.update_preview).pack(side="right", padx=(0, 16))
        ttk.Label(top, text=T("Pro Reihe")).pack(side="right", padx=(0, 6))
        self.canvas = tk.Canvas(main, highlightthickness=0, height=330, background="#2c2e34")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.schedule())
        self.canvas.bind("<Motion>", self._pv_hover)
        self.canvas.bind("<Leave>", lambda e: self._pv_highlight(None))
        self.canvas.bind("<ButtonPress-1>", self._pv_down)
        self.canvas.bind("<B1-Motion>", self._pv_drag)
        self.canvas.bind("<ButtonRelease-1>", self._pv_up)
        self.canvas.bind("<MouseWheel>", self._pv_wheel)                       # Windows
        self.canvas.bind("<Button-4>", lambda e: self._pv_wheel(e, 1))        # Linux
        self.canvas.bind("<Button-5>", lambda e: self._pv_wheel(e, -1))
        self.canvas.bind("<Escape>", lambda e: self._set_sel([]))
        self.canvas.bind("<Delete>", lambda e: self.delete_elements())
        for key, vert in (("h", False), ("H", False), ("v", True), ("V", True)):
            # nur ohne Strg – sonst würde Strg+V zusätzlich spiegeln
            self.canvas.bind(f"<KeyPress-{key}>", lambda e, vert=vert: None if e.state & 0x0004 else self.mirror(vert))
        self.canvas.bind("<Button-3>", self._pv_menu)
        self.canvas.bind("<Control-a>", lambda e: (self._set_sel(sorted(self._hits)), "break")[1])
        self.hint = ttk.Label(main, text="", style="Hint.TLabel")
        self.hint.grid(row=3, column=0, sticky="w", pady=(4, 0))
        main.bind("<Configure>", lambda e: self.hint.config(wraplength=max(e.width - 20, 300)), add="+")

        self.edit_box = ttk.Frame(main)
        self.edit_box.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        self.edit_box.columnconfigure(0, weight=1)
        self.editors = {
            "streifen": StripeEditor(self.edit_box, self.changed),
            "abzeichen": BadgeEditor(self.edit_box, self.changed),
            "bild": ImageEditor(self.edit_box, self.changed),
        }

        foot = ttk.Frame(self)
        foot.pack(fill="x", side="bottom", before=body)
        link = ttk.Label(foot, text=f"{credit()}  ·  {CLAN_URL}", style="Link.TLabel", cursor="hand2",
                         padding=(16, 4))
        link.pack(side="right")
        link.bind("<Button-1>", lambda e: webbrowser.open(CLAN_URL))
        ttk.Label(foot, text=made_by() + "   ·", style="Hint.TLabel").pack(side="right")
        self.status = ttk.Label(foot, text="", style="Hint.TLabel", padding=(16, 4))
        self.status.pack(side="left", fill="x", expand=True)

    # ------------------------------------------------------ Liste
    def _thumb(self, it):
        key = json.dumps(it, sort_keys=True)
        if key not in self._thumbs:
            try:
                im = render_item(it, 1).resize((THUMB_W, THUMB_H), Image.LANCZOS)
            except Exception:  # noqa: BLE001
                im = Image.new("RGBA", (THUMB_W, THUMB_H), (90, 0, 0, 255))
            self._thumbs[key] = ImageTk.PhotoImage(im)
        return self._thumbs[key]

    def _text(self, i, it):
        return f"  {i + 1}.  {it.get('name', '')}\n       {T(TYPE_LABEL[item_type(it)])}"

    def _refresh_list(self):
        if len(self._thumbs) > 400:   # Vorschaubild-Speicher begrenzen
            self._thumbs.clear()
        if hasattr(self, "_undo"):
            self._mark()
        self.tree.delete(*self.tree.get_children())
        for i, it in enumerate(self.items):
            self.tree.insert("", "end", iid=str(i), text=f"  {i + 1}.  {it.get('name', '')}",
                             image=self._thumb(it))
        if self.items:
            self.tree.selection_set(str(self.current))
            self.tree.see(str(self.current))

    def _update_row(self):
        it = self.items[self.current]
        self.tree.item(str(self.current), text=f"  {self.current + 1}.  {it.get('name', '')}",
                       image=self._thumb(it))

    def _on_select(self):
        sel = self.tree.selection()
        if sel and int(sel[0]) != self.current:
            self._select(int(sel[0]))

    def _select(self, idx):
        if not self.items:
            self.items.append(B.default_badge())
            self._refresh_list()
        idx = max(0, min(idx, len(self.items) - 1))
        if idx != self.current:
            self._sel = []
        self.current = idx
        it = self.items[self.current]
        self._loading_name = True
        self.var_name.set(it.get("name", ""))
        self._loading_name = False
        for ed in self.editors.values():
            ed.grid_forget()
        ed = self.editors[item_type(it)]
        ed.grid(row=0, column=0, sticky="nsew")
        ed.load(it)
        self._shown = True
        if self.tree.selection() != (str(self.current),):
            self.tree.selection_set(str(self.current))
        self.tree.see(str(self.current))
        self.update_preview()

    def _rename(self):
        if self._loading_name or not self.items:
            return
        self.items[self.current]["name"] = self.var_name.get()
        self._update_row()
        self._mark()

    def add_item(self, template):
        it = copy.deepcopy(template)
        t = it.setdefault("type", "streifen")
        if t == "abzeichen":
            it = B.upgrade({**B.default_badge(), **it})
        elif t == "streifen":
            it = ribbon_item(it)
        self.items.append(it)
        self.current = len(self.items) - 1
        self._refresh_list()
        self._select(self.current)

    def open_ki(self):
        """Fenster für Entwürfe mit der lokalen KI (nur einmal offen)."""
        if self.ki_window is not None and self.ki_window.winfo_exists():
            self.ki_window.lift()
            self.ki_window.focus_set()
            return
        self.ki_window = ki_dialog.KIDialog(self, self.ki_server, render_item,
                                            "Accent.TButton" if sv_ttk else "TButton")

    def import_image(self):
        p = filedialog.askopenfilename(filetypes=[(T("Bilder"), "*.png *.jpg *.jpeg")])
        if p:
            self.add_item({"type": "bild", "name": os.path.splitext(os.path.basename(p))[0], "path": p})

    def duplicate(self):
        it = copy.deepcopy(self.items[self.current])
        it["name"] = it.get("name", "") + T(" (Kopie)")
        self.items.insert(self.current + 1, it)
        self.current += 1
        self._refresh_list()
        self._select(self.current)

    def delete(self):
        if len(self.items) <= 1:
            return
        if messagebox.askyesno(APP_TITLE, T("„{name}“ löschen?").format(name=self.items[self.current].get('name', ''))):
            self.items.pop(self.current)
            self.current = min(self.current, len(self.items) - 1)
            self._refresh_list()
            self._select(self.current)

    def move(self, d):
        j = self.current + d
        if 0 <= j < len(self.items):
            self.items[self.current], self.items[j] = self.items[j], self.items[self.current]
            self.current = j
            self._refresh_list()
            self.update_preview()

    # ------------------------------------------------------ Rückgängig / Speichern-Hinweis
    def _state(self):
        return json.dumps({"items": self.items, "current": self.current}, sort_keys=True)

    def _record(self):
        """Nach einer Änderung (gebündelt) den alten Stand in den Rückgängig-Speicher legen."""
        self._undo_job = None
        st = self._state()
        if st != self._last_state:
            self._undo.append(self._last_state)
            del self._undo[:-60]
            self._redo.clear()
            self._last_state = st
            self.dirty = True
            self._update_title()

    def _mark(self):
        if self._undo_job:
            self.after_cancel(self._undo_job)
        self._undo_job = self.after(400, self._record)

    def _restore(self, st):
        data = json.loads(st)
        self.items, self.current = data["items"], data["current"]
        self._last_state = st
        self.dirty = True
        self._update_title()
        self._refresh_list()
        self._select(self.current)

    def undo(self):
        self._record()
        if self._undo:
            self._redo.append(self._last_state)
            self._restore(self._undo.pop())

    def redo(self):
        if self._redo:
            self._undo.append(self._last_state)
            self._restore(self._redo.pop())

    def about(self):
        win = tk.Toplevel(self)
        win.title(T("Über Ribbon Designer"))
        win.resizable(False, False)
        win.transient(self)
        fr = ttk.Frame(win, padding=24)
        fr.pack(fill="both", expand=True)
        img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        B._draw_star(img, 48, 50, 42, "Gold", 2)
        win._ico = ImageTk.PhotoImage(img)
        ttk.Label(fr, image=win._ico).grid(row=0, column=0, rowspan=4, padx=(0, 20), sticky="n")
        ttk.Label(fr, text=APP_TITLE, style="Title.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(fr, text=f"Version {BUILD}   ·   {made_by()}", style="Hint.TLabel").grid(row=1, column=1,
                                                                                   sticky="w")
        ttk.Label(fr, text=f"{credit()}.\n" + T("Ordensbänder und Bild-Ribbons gestalten und als PNG für die "
                                                "Website oder für Arma exportieren."), justify="left").grid(row=2, column=1, sticky="w", pady=(12, 12))
        btns = ttk.Frame(fr)
        btns.grid(row=3, column=1, sticky="w")
        ttk.Button(btns, text=T("{clan}-Portal besuchen").format(clan=CLAN_NAME), style="Accent.TButton" if sv_ttk else "TButton",
                   command=lambda: webbrowser.open(CLAN_URL)).pack(side="left")
        ttk.Button(btns, text=T("Schließen"), command=win.destroy).pack(side="left", padx=8)
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - win.winfo_height()) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        win.grab_set()

    def _update_title(self):
        self.title(("● " if self.dirty else "") + f"{APP_TITLE} – {credit()}")

    def on_close(self):
        if self.dirty:
            r = messagebox.askyesnocancel(APP_TITLE, T("Änderungen am Projekt speichern?"))
            if r is None:
                return
            if r and not self.save_project():
                return
        self.destroy()
        self.ki_server.stop()

    # ------------------------------------------------------ Vorschau
    def changed(self):
        self._mark()
        self.schedule()
        if self._thumb_job:
            self.after_cancel(self._thumb_job)
        self._thumb_job = self.after(600, self._update_row)

    def schedule(self):
        """Erst schnell (grob) zeichnen, kurz danach in voller Qualität – Regler bleiben flüssig."""
        if self._job:
            self.after_cancel(self._job)
        if getattr(self, "_full_job", None):
            self.after_cancel(self._full_job)
        self._job = self.after(40, lambda: self.update_preview(fast=True))
        self._full_job = self.after(450, self.update_preview)

    def _int(self, var, default):
        try:
            return max(1, int(var.get()))
        except (tk.TclError, ValueError):
            return default

    def update_preview(self, fast=False):
        self._job = None
        if not self.items:
            return
        cw = max(self.canvas.winfo_width(), 200)
        ch = max(self.canvas.winfo_height(), 120)
        rack = self.var_view.get() == "Leiste"
        it = self.items[self.current]
        hits = {}
        try:
            if rack:
                per_row, cell_h, gap = self._int(self.var_per_row, 3), 60, 2
                img = render_rack(self.items, per_row, cell_h=cell_h, gap=gap)
            else:
                img = render_item(it, 1 if fast or ch <= 300 else 2, hits=hits)
        except Exception as exc:  # noqa: BLE001
            self.status.config(text=T("Fehler beim Zeichnen: {err}").format(err=exc))
            return
        f = min((cw - 60) / img.width, (ch - 50) / img.height, 3.0)
        if abs(f - 1) > 0.03:
            img = img.resize((max(int(img.width * f), 1), max(int(img.height * f), 1)),
                             Image.BILINEAR if fast else Image.LANCZOS)
        x0, y0 = (cw - img.width) // 2, (ch - img.height) // 2
        if rack:
            _, _, pos = rack_layout(len(self.items), per_row, cell_h, gap)
            cell_w = int(cell_h * CELL_W / CELL_H)
            self._pv = ("rack", [(x0 + x * f, y0 + y * f, x0 + (x + cell_w) * f, y0 + (y + cell_h) * f)
                                 for x, y in pos])
            self._hits = {}
        else:
            self._pv = ("item", x0, y0, img.width / CELL_W)
            self._hits = hits
        if self._bg_key != (cw, ch, self.dark):
            bg = checker(cw, ch, self.dark).convert("RGBA")
            self._bg_key, self._bg = (cw, ch, self.dark), bg
        bg = self._bg.copy()
        # weicher Schatten unter dem Ribbon
        sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([x0 + 4, y0 + 8, x0 + img.width + 4, y0 + img.height + 8],
                                     fill=(0, 0, 0, 120))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        bg.alpha_composite(img, (x0, y0))
        self._tk = ImageTk.PhotoImage(bg)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self._tk, anchor="nw")
        if rack:
            self._sel = []
            self.hint.config(text=T("Tipp: Ribbons in der Leiste mit der Maus an eine andere Stelle ziehen, "
                                    "um die Reihenfolge zu ändern."))
        elif item_type(it) in ELEMENT_TYPES:
            self.hint.config(text=T("Tipp: Elemente mit der Maus ziehen · am Griff ⟳ oder mit dem Mausrad drehen "
                                    "(Umschalt = 15°-Schritte bzw. fein) · Strg+Klick = mehrere · Strg+A = alle · "
                                    "Strg+C / Strg+V = kopieren / einfügen (auch Bilder aus anderen Programmen) · "
                                    "H / V = spiegeln · Entf = entfernen · Rechtsklick = Menü"))
            self._draw_sel()
        else:
            self.hint.config(text="")
        name = os.path.basename(self.project_path) if self.project_path else T("nicht gespeichert")
        self.status.config(text=T("{n} Einträge   ·   Projekt: {name}   ·   Ausgewählt: {sel} ({typ})").format(
            n=len(self.items), name=name, sel=it.get('name', ''), typ=T(TYPE_LABEL[item_type(it)])))

    # ------------------------------------------------------ Ziehen und Drehen mit der Maus
    # Element → (Schlüssel waagerecht, senkrecht, Drehung, Anzeigename)
    DRAG_KEYS = {"kranz": ("wreath_x", "wreath_y", "wreath_rot", "Kranz"),
                 "symbol": ("symbol_x", "symbol_y", "symbol_rot", "Symbol"),
                 "sterne": ("star_x", "star_y", "star_rot", "Sterne"),
                 "text": ("text_x", "text_y", "text_rot", "Text")}
    DRAG_LIMIT = (200, 70)
    HANDLE = 26   # Abstand des Dreh-Griffs über der Auswahl (Pixel)

    def _elem(self, key):
        """(Daten-Dict, Schlüssel x, y, Drehung, Anzeigename) eines Elements der Vorschau."""
        it = self.items[self.current]
        if key.startswith("extra"):
            i = int(key[5:])
            return it["extra_symbols"][i], "x", "y", "rot", BadgeEditor.extra_label(i)
        kx, ky, kr, label = self.DRAG_KEYS[key]
        return it, kx, ky, kr, T(label)

    def _valid(self, key):
        if key in self.DRAG_KEYS:
            return True
        ex = self.items[self.current].get("extra_symbols") or []
        return key.startswith("extra") and key[5:].isdigit() and int(key[5:]) < len(ex)

    def _pv_unit(self, e):
        _, x0, y0, u = self._pv
        return (e.x - x0) / u, (e.y - y0) / u

    def _pv_element(self, e):
        """Element unter der Maus (kleinstes zuerst, damit z. B. Sterne im Kranz greifbar sind)."""
        if not self._pv or self._pv[0] != "item" or not self._hits:
            return None
        ux, uy = self._pv_unit(e)
        pad = 3
        found = [(abs((b[2] - b[0]) * (b[3] - b[1])), k) for k, b in self._hits.items()
                 if b[0] - pad <= ux <= b[2] + pad and b[1] - pad <= uy <= b[3] + pad]
        return min(found)[1] if found else None

    def _rack_cell(self, e):
        if not self._pv or self._pv[0] != "rack":
            return None
        for i, (a, b, c, d) in enumerate(self._pv[1]):
            if a <= e.x <= c and b <= e.y <= d:
                return i
        return None

    def _box(self, keys):
        """Gemeinsamer Umriss der Elemente in Canvas-Pixeln (oder None)."""
        if not self._pv or self._pv[0] != "item":
            return None
        bs = [self._hits[k] for k in keys if k in self._hits]
        if not bs:
            return None
        _, x0, y0, u = self._pv
        return (x0 + min(b[0] for b in bs) * u, y0 + min(b[1] for b in bs) * u,
                x0 + max(b[2] for b in bs) * u, y0 + max(b[3] for b in bs) * u)

    def _handle_pos(self):
        box = self._box(self._sel)
        if not box:
            return None
        return (box[0] + box[2]) / 2, max(box[1] - self.HANDLE, 10)

    def _set_sel(self, keys):
        self._sel = [k for k in keys if self._valid(k)]
        self._draw_sel()

    def _draw_sel(self):
        """Ausgewählte Elemente markieren und den Dreh-Griff ⟳ darüber zeichnen."""
        c = self.canvas
        c.delete("sel")
        self._sel = [k for k in self._sel if k in self._hits and self._valid(k)]
        if not self._sel or not self._pv or self._pv[0] != "item":
            return
        _, x0, y0, u = self._pv
        for k in self._sel:
            b = self._hits[k]
            c.create_rectangle(x0 + b[0] * u - 3, y0 + b[1] * u - 3, x0 + b[2] * u + 3, y0 + b[3] * u + 3,
                               outline="#57c8ff", width=2, tags="sel")
        box = self._box(self._sel)
        hx, hy = self._handle_pos()
        c.create_line(hx, box[1] - 3, hx, hy + 9, fill="#57c8ff", width=2, tags="sel")
        c.create_oval(hx - 10, hy - 10, hx + 10, hy + 10, fill="#57c8ff", outline="#ffffff", width=2, tags="sel")
        c.create_text(hx, hy, text="⟳", fill="#0b1b2b", font=(FONT, 11, "bold"), tags="sel")
        names = " + ".join(self._elem(k)[4] for k in self._sel) if len(self._sel) <= 4 else \
            T("{n} Elemente").format(n=len(self._sel))
        rot = ""
        if len(self._sel) == 1:
            d, _, _, kr, _ = self._elem(self._sel[0])
            rot = f"   {int(float(d.get(kr, 0)))}°"
        # Beschriftung unter der Auswahl, damit sie dem Dreh-Griff nicht in die Quere kommt
        c.create_text(box[0], box[3] + 5, text=names + rot, anchor="nw", fill="#57c8ff",
                      font=(FONT, 9, "bold"), tags="sel")

    def _on_handle(self, e):
        h = self._handle_pos() if self._sel else None
        return bool(h) and (e.x - h[0]) ** 2 + (e.y - h[1]) ** 2 <= 14 ** 2

    def _pv_highlight(self, key):
        self.canvas.delete("hl")
        if key and key not in self._sel and self._pv and self._pv[0] == "item" and key in self._hits \
                and self._valid(key):
            _, x0, y0, u = self._pv
            b = self._hits[key]
            self.canvas.create_rectangle(x0 + b[0] * u - 3, y0 + b[1] * u - 3, x0 + b[2] * u + 3, y0 + b[3] * u + 3,
                                         outline="#57c8ff", dash=(4, 3), width=1, tags="hl")
            self.canvas.create_text(x0 + b[0] * u, y0 + b[1] * u - 6, text=self._elem(key)[4], anchor="sw",
                                    fill="#57c8ff", font=(FONT, 9, "bold"), tags="hl")

    def _pv_hover(self, e):
        if self._drag:
            return
        if self._pv and self._pv[0] == "rack":
            self.canvas.config(cursor="hand2" if self._rack_cell(e) is not None else "")
            return
        if self._on_handle(e):
            try:
                self.canvas.config(cursor="exchange")
            except tk.TclError:
                self.canvas.config(cursor="hand2")
            self._pv_highlight(None)
            return
        key = self._pv_element(e)
        self.canvas.config(cursor="fleur" if key else "")
        self._pv_highlight(key)

    def _snapshot(self, keys):
        """Ausgangswerte für Verschieben/Drehen: Mitte (Grund-Einheiten), x, y, Drehung je Element."""
        snap = {}
        for k in keys:
            if k not in self._hits or not self._valid(k):
                continue
            b = self._hits[k]
            d, kx, ky, kr, _ = self._elem(k)
            snap[k] = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, float(d.get(kx, 0)), float(d.get(ky, 0)),
                       float(d.get(kr, 0)))
        return snap

    def _pv_down(self, e):
        self._drag = None
        self.canvas.focus_set()
        if self._pv and self._pv[0] == "rack":
            i = self._rack_cell(e)
            if i is not None:
                self._drag = ("rack", i)
                if i != self.current:
                    self._select(i)
            return
        if self._on_handle(e):
            snap = self._snapshot(self._sel)
            box = self._box(self._sel)
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            self._drag = ("rot", cx, cy, math.atan2(e.y - cy, e.x - cx), snap)
            return
        key = self._pv_element(e)
        if e.state & 0x0004:  # Strg: Auswahl erweitern / verkleinern
            if key:
                self._set_sel([k for k in self._sel if k != key] if key in self._sel else self._sel + [key])
            return
        if not key:
            self._set_sel([])
            return
        if key not in self._sel:
            self._set_sel([key])
        if key.startswith("extra"):
            self.editors[item_type(self.items[self.current])].show_extra(int(key[5:]))
        self._pv_highlight(None)
        self._drag = ("move", e.x, e.y, self._snapshot(self._sel))

    @staticmethod
    def _norm_angle(a):
        return int(round((a + 180) % 360 - 180))

    def _apply_rotation(self, delta, snap):
        """Elemente um delta Grad drehen. Mehrere Elemente drehen gemeinsam um ihre gemeinsame Mitte."""
        lx, ly = self.DRAG_LIMIT
        if len(snap) > 1:
            gx = (min(v[0] for v in snap.values()) + max(v[0] for v in snap.values())) / 2
            gy = (min(v[1] for v in snap.values()) + max(v[1] for v in snap.values())) / 2
        ca, sa = math.cos(math.radians(delta)), math.sin(math.radians(delta))
        for k, (mx, my, vx, vy, vr) in snap.items():
            d, kx, ky, kr, _ = self._elem(k)
            d[kr] = self._norm_angle(vr + delta)
            if len(snap) > 1:  # Lage um die gemeinsame Mitte mitdrehen
                dx, dy = mx - gx, my - gy
                nx, ny = gx + ca * dx - sa * dy, gy + sa * dx + ca * dy
                d[kx] = int(max(-lx, min(lx, round(vx + nx - mx))))
                d[ky] = int(max(-ly, min(ly, round(vy + ny - my))))

    def mirror(self, vertical=False):
        """Auswahl spiegeln (H = waagerecht, V = senkrecht). Symbole werden selbst gespiegelt, bei mehreren
        Elementen wird außerdem ihre Lage an der gemeinsamen Mitte gespiegelt."""
        it = self.items[self.current]
        if item_type(it) not in ELEMENT_TYPES:
            return
        snap = self._snapshot(self._sel)
        if not snap:
            return
        if len(snap) > 1:
            lo = min(v[1 if vertical else 0] for v in snap.values())
            hi = max(v[1 if vertical else 0] for v in snap.values())
            mid = (lo + hi) / 2
        lx, ly = self.DRAG_LIMIT
        for k, (mx, my, vx, vy, vr) in snap.items():
            d, kx, ky, kr, _ = self._elem(k)
            fk = ("flip_v" if vertical else "flip_h") if k.startswith("extra") else \
                ("symbol_flip_v" if vertical else "symbol_flip_h") if k == "symbol" else None
            if fk:
                d[fk] = not d.get(fk, False)
            d[kr] = self._norm_angle(-vr)          # gespiegelt dreht sich die Richtung um
            if len(snap) > 1:
                if vertical:
                    d[ky] = int(max(-ly, min(ly, round(vy + 2 * (mid - my)))))
                else:
                    d[kx] = int(max(-lx, min(lx, round(vx + 2 * (mid - mx)))))
        self.editors[item_type(it)].load(it)
        self.changed()
        self.update_preview()

    def _live(self):
        """Während des Ziehens schnell neu zeichnen."""
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(30, lambda: self.update_preview(fast=True))

    def _pv_drag(self, e):
        if not self._drag:
            return
        if self._drag[0] == "rack":
            j = self._rack_cell(e)
            self.canvas.delete("hl")
            if j is not None and self._pv:
                a, b, c, d = self._pv[1][j]
                self.canvas.create_rectangle(a - 2, b - 2, c + 2, d + 2, outline="#57c8ff", width=2, tags="hl")
            return
        if self._drag[0] == "rot":
            _, cx, cy, a0, snap = self._drag
            delta = math.degrees(math.atan2(e.y - cy, e.x - cx) - a0)
            if e.state & 0x0001:  # Umschalt: in 15°-Schritten einrasten
                delta = round(delta / 15) * 15
            self._apply_rotation(delta, snap)
            self._live()
            return
        _, sx, sy, snap = self._drag
        u = self._pv[3]
        lx, ly = self.DRAG_LIMIT
        for k, (_, _, vx, vy, _) in snap.items():
            d, kx, ky, _, _ = self._elem(k)
            d[kx] = int(max(-lx, min(lx, round(vx + (e.x - sx) / u))))
            d[ky] = int(max(-ly, min(ly, round(vy + (e.y - sy) / u))))
        self._live()

    def _pv_up(self, e):
        d, self._drag = self._drag, None
        if not d:
            return
        if d[0] == "rack":
            self.canvas.delete("hl")
            j = self._rack_cell(e)
            if j is not None and j != d[1]:
                self._move_to(d[1], j)
            return
        self.editors[item_type(self.items[self.current])].load(self.items[self.current])
        self.changed()

    def _pv_wheel(self, e, direction=None):
        """Mausrad über einem Element (oder der Auswahl) dreht es: 5° je Raste, mit Umschalt 1°."""
        if not self._pv or self._pv[0] != "item":
            return
        key = self._pv_element(e)
        keys = self._sel if (key in self._sel or (not key and self._sel)) else ([key] if key else [])
        if not keys:
            return
        if keys != self._sel:
            self._set_sel(keys)
        if direction is None:
            direction = 1 if e.delta > 0 else -1
        step = 1 if e.state & 0x0001 else 5
        self._apply_rotation(-direction * step, self._snapshot(keys))   # Rad hoch = gegen den Uhrzeigersinn
        self.editors[item_type(self.items[self.current])].load(self.items[self.current])
        self._live()
        self.changed()
        return "break"

    def _move_to(self, i, j):
        it = self.items.pop(i)
        self.items.insert(j, it)
        self.current = j
        self._refresh_list()
        self._select(j)

    # ------------------------------------------------------ Liste: Ziehen zum Umsortieren
    def _tree_down(self, e):
        row = self.tree.identify_row(e.y)
        self._tree_from = int(row) if row else None

    def _tree_drag(self, e):
        if self._tree_from is None:
            return
        row = self.tree.identify_row(e.y)
        self.tree.config(cursor="sb_v_double_arrow" if row and int(row) != self._tree_from else "")

    def _tree_up(self, e):
        src, self._tree_from = self._tree_from, None
        self.tree.config(cursor="")
        row = self.tree.identify_row(e.y)
        if src is not None and row and int(row) != src:
            self._move_to(src, int(row))

    # ------------------------------------------------------ Kopieren / Einfügen
    PROPS = {"kranz": ("wreath", "wreath_style", "wreath_metal", "wreath_size", "wreath_x", "wreath_y", "wreath_rot"),
             "sterne": ("stars", "star_layout", "star_metal", "star_size", "star_x", "star_y", "star_rot",
                        "star_avoid"),
             "text": ("text", "text_color", "text_size", "text_pos", "text_plate", "text_x", "text_y", "text_rot")}

    def _clip_key(self, fn):
        w = self.focus_get()
        if isinstance(w, (tk.Entry, ttk.Entry, tk.Spinbox, tk.Text)):
            return None          # Text in Feldern normal kopieren/einfügen
        fn()
        return "break"

    def _symbol_as_extra(self, key):
        """Hauptsymbol oder Zusatzsymbol als eigenständiges Symbol (für die Zwischenablage)."""
        it = self.items[self.current]
        if key == "symbol":
            ex = {"symbol": it.get("symbol"), "arrangement": B.arrangement(it), "symbol2": it.get("symbol2"),
                  "file": it.get("symbol_file", ""), "tint": it.get("symbol_tint", "Original"),
                  "size": it.get("symbol_size", 1.0), "x": it.get("symbol_x", 0), "y": it.get("symbol_y", 0),
                  "rot": it.get("symbol_rot", 0), "flip_h": it.get("symbol_flip_h", False),
                  "flip_v": it.get("symbol_flip_v", False)}
        else:
            ex = copy.deepcopy(it["extra_symbols"][int(key[5:])])
        f = ex.get("file", "")
        if ex.get("symbol") == "Eigenes Bild" and f and not f.startswith("data:"):
            im = B.open_image(resolve(f))   # eigenes Bild mitnehmen – klappt so auch auf anderen PCs
            if im is not None:
                ex["file"] = B.embed_image(im)
        return ex

    @staticmethod
    def _portable(it):
        """Kopie eines Eintrags, in der verwendete Bilddateien eingebettet sind (für andere PCs/Programme)."""
        it = copy.deepcopy(it)

        def embed(path, side):
            if path and not path.startswith("data:"):
                im = B.open_image(resolve(path))
                if im is not None:
                    return B.embed_image(im, side)
            return path
        if item_type(it) == "bild":
            it["path"] = embed(it.get("path", ""), 1320)
        elif item_type(it) in ELEMENT_TYPES:
            it["symbol_file"] = embed(it.get("symbol_file", ""), 400)
            for ex in it.get("extra_symbols") or []:
                ex["file"] = embed(ex.get("file", ""), 400)
        return it

    def copy(self):
        """Strg+C: ausgewählte Elemente der Vorschau – sonst den ganzen Eintrag – kopieren."""
        if not self.items:
            return
        it = self.items[self.current]
        keys = [k for k in self._sel if self._valid(k)] if item_type(it) in ELEMENT_TYPES else []
        try:
            if keys:
                data = {"kind": "elements", "symbols": [self._symbol_as_extra(k) for k in keys
                                                        if k == "symbol" or k.startswith("extra")],
                        "props": {k: {p: it.get(p) for p in self.PROPS[k]} for k in keys if k in self.PROPS}}
                img = render_only(it, keys)
                msg = T("{n} Element(e) kopiert – mit Strg+V einfügen, auch in anderen Programmen als Bild.")\
                    .format(n=len(keys))
            else:
                data = {"kind": "item", "item": self._portable(it)}
                img = render_item(it, 2)
                msg = T("Eintrag „{name}“ kopiert – mit Strg+V einfügen, auch in anderen Programmen als Bild.")\
                    .format(name=it.get("name", ""))
            CB.put(self, data, img)
            self.status.config(text=msg)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, T("Kopieren fehlgeschlagen:\n{err}").format(err=exc))

    def paste(self):
        """Strg+V: Symbole/Elemente, ganze Einträge oder Bilder aus anderen Programmen einfügen."""
        kind, data = CB.get(self)
        if kind is None:
            self.status.config(text=T("Die Zwischenablage enthält kein Bild und kein Symbol."))
            return
        if kind == "data" and data.get("kind") == "item" and isinstance(data.get("item"), dict):
            self.add_item(data["item"])
            self.status.config(text=T("Eintrag eingefügt."))
            return
        if kind == "image":
            symbols, props = [dict(B.default_extra(0), symbol="Eigenes Bild", file=B.embed_image(data), x=0,
                                   size=0.8)], {}
        else:
            symbols = [s for s in data.get("symbols", []) if isinstance(s, dict)]
            props = {k: v for k, v in (data.get("props") or {}).items() if k in self.PROPS and isinstance(v, dict)}
        if item_type(self.items[self.current]) not in ELEMENT_TYPES:
            if kind == "image":   # in eine Leiste ohne Bild-Ribbon: als fertiges Bild übernehmen
                self.add_item({"type": "bild", "name": T("Eingefügtes Bild"), "path": B.embed_image(data, 1320)})
                return
            self.add_item(self._localized(B.default_badge()))
        it = self.items[self.current]
        extras = it.setdefault("extra_symbols", [])
        taken = {(e.get("symbol"), e.get("x"), e.get("y")) for e in extras}
        taken.add((it.get("symbol"), it.get("symbol_x"), it.get("symbol_y")))
        new_keys = []
        for sym in symbols:
            sym = {**B.default_extra(len(extras)), **copy.deepcopy(sym)}
            while (sym.get("symbol"), sym.get("x"), sym.get("y")) in taken:   # nicht genau übereinander legen
                sym["x"] = min(200, int(sym.get("x", 0)) + 16)
                sym["y"] = min(70, int(sym.get("y", 0)) + 8)
                if sym["x"] == 200 and sym["y"] == 70:
                    break
            taken.add((sym.get("symbol"), sym.get("x"), sym.get("y")))
            extras.append(sym)
            new_keys.append(f"extra{len(extras) - 1}")
        for key, vals in props.items():
            it.update({p: v for p, v in vals.items() if p in self.PROPS[key]})
            new_keys.append(key)
        ed = self.editors[item_type(it)]
        ed.load(it)
        if symbols:
            ed.show_extra(len(extras) - 1)
        self._sel = new_keys
        self.changed()
        self.update_preview()
        self.status.config(text=T("{n} Element(e) eingefügt.").format(n=len(new_keys)))

    def delete_elements(self):
        """Entf: ausgewählte Elemente entfernen (Zusatzsymbole löschen, sonst ausblenden)."""
        it = self.items[self.current]
        if item_type(it) not in ELEMENT_TYPES or not self._sel:
            return
        extras = it.get("extra_symbols") or []
        for k in sorted(self._sel, key=lambda k: -int(k[5:]) if k.startswith("extra") else 1):
            if k.startswith("extra") and int(k[5:]) < len(extras):
                extras.pop(int(k[5:]))
            elif k == "symbol":
                it["symbol"] = "Keins"
            elif k == "kranz":
                it["wreath"] = False
            elif k == "sterne":
                it["stars"] = 0
            elif k == "text":
                it["text"] = ""
        self._sel = []
        self.editors[item_type(it)].load(it)
        self.changed()
        self.update_preview()

    def _pv_menu(self, e):
        """Rechtsklick in der Vorschau."""
        if self._pv and self._pv[0] == "item":
            key = self._pv_element(e)
            if key and key not in self._sel:
                self._set_sel([key])
        m = tk.Menu(self, tearoff=False)
        has = bool(self._sel) and item_type(self.items[self.current]) in ELEMENT_TYPES
        m.add_command(label=T("Kopieren"), accelerator=T("Strg+C"), command=self.copy)
        m.add_command(label=T("Einfügen"), accelerator=T("Strg+V"), command=self.paste)
        m.add_command(label=T("Duplizieren"), state="normal" if has else "disabled",
                      command=lambda: (self.copy(), self.paste()))
        m.add_command(label=T("Entfernen"), accelerator=T("Entf"), state="normal" if has else "disabled",
                      command=self.delete_elements)
        m.add_separator()
        m.add_command(label=T("Waagerecht spiegeln"), accelerator="H", state="normal" if has else "disabled",
                      command=lambda: self.mirror(False))
        m.add_command(label=T("Senkrecht spiegeln"), accelerator="V", state="normal" if has else "disabled",
                      command=lambda: self.mirror(True))
        m.add_separator()
        m.add_command(label=T("Alles auswählen"), accelerator=T("Strg+A"),
                      command=lambda: self._set_sel(sorted(self._hits)))
        m.add_command(label=T("＋ Symbol hinzufügen"), command=lambda: self.editors[item_type(
            self.items[self.current])].add_extra() if item_type(self.items[self.current]) in ELEMENT_TYPES else None)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    # ------------------------------------------------------ Export
    def _quality(self):
        try:
            return int(self.var_q.get()[0])
        except ValueError:
            return 3

    @staticmethod
    def _safe(name):
        return "".join(c if c.isalnum() or c in "-_ " else "_" for c in name).strip() or "ribbon"

    def _export(self, fn):
        try:
            self.config(cursor="watch")
            self.update_idletasks()
            fn()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, T("Export fehlgeschlagen:\n{err}").format(err=exc))
        finally:
            self.config(cursor="")

    def export_current(self):
        it = self.items[self.current]
        p = filedialog.asksaveasfilename(defaultextension=".png",
                                         initialfile=self._safe(it.get("name", "")) + ".png",
                                         filetypes=[(T("PNG-Bild"), "*.png")])
        if p:
            self._export(lambda: save_png(render_item(it, self._quality()), p))
            self.status.config(text=T("Gespeichert: {path}").format(path=p))

    def export_all(self):
        folder = filedialog.askdirectory(title=T("Ordner für die PNG-Dateien"))
        if not folder:
            return

        def run():
            for i, it in enumerate(self.items, 1):
                self.status.config(text=T("Exportiere {i}/{n} …").format(i=i, n=len(self.items)))
                self.update_idletasks()
                save_png(render_item(it, self._quality()),
                         os.path.join(folder, f"{i:02d}_{self._safe(it.get('name', ''))}.png"))
        self._export(run)
        self.status.config(text=T("{n} Dateien gespeichert in {folder}").format(n=len(self.items), folder=folder))

    def export_rack(self):
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile=T("ribbon_leiste.png"),
                                         filetypes=[(T("PNG-Bild"), "*.png")])
        if p:
            cell = self._int(self.var_cell, 76)
            self._export(lambda: save_png(render_rack(self.items, self._int(self.var_per_row, 3), cell_h=cell,
                                                      gap=max(1, cell // 30)), p))
            self.status.config(text=T("Gespeichert: {path}").format(path=p))

    # ------------------------------------------------------ Export für Arma
    def export_arma(self):
        """Dialog: Ribbons als Arma-3-Abzeichen (.paa + config) oder für Arma Reforger / Arma 4 exportieren."""
        win = tk.Toplevel(self)
        win.title(T("Für Arma exportieren"))
        win.resizable(False, False)
        win.transient(self)
        fr = ttk.Frame(win, padding=20)
        fr.pack(fill="both", expand=True)
        st = self.settings
        game = tk.StringVar(value=st.get("arma_game", "a3"))
        what = tk.StringVar(value="current")
        fmt = tk.StringVar()
        prefix = tk.StringVar(value=st.get("arma_prefix", CLAN_NAME))
        author = tk.StringVar(value=st.get("arma_author", CLAN_NAME))
        folder = tk.StringVar(value=st.get("arma_folder", os.path.expanduser("~")))
        tool = A.find_imagetopaa()
        use_tool = tk.BooleanVar(value=bool(tool))
        fmts = {}

        def row(r, label, widget):
            ttk.Label(fr, text=T(label)).grid(row=r, column=0, sticky="nw", pady=6, padx=(0, 14))
            widget.grid(row=r, column=1, sticky="w", pady=6)

        g = ttk.Frame(fr)
        for val, txt in (("a3", "Arma 3"), ("enf", "Arma Reforger / Arma 4 (Enfusion)")):
            ttk.Radiobutton(g, text=T(txt), value=val, variable=game, command=lambda: update()).pack(anchor="w")
        row(0, "Spiel", g)
        w = ttk.Frame(fr)
        for val, txt in (("current", "Aktueller Eintrag"), ("all", "Alle Einträge einzeln"), ("rack", "Ribbon-Leiste")):
            ttk.Radiobutton(w, text=T(txt), value=val, variable=what).pack(anchor="w")
        row(1, "Was", w)
        cb = ttk.Combobox(fr, textvariable=fmt, state="readonly", width=34)
        row(2, "Format", cb)
        row(3, "Kürzel (Mod/Klassen)", ttk.Entry(fr, textvariable=prefix, width=18))
        row(4, "Autor", ttk.Entry(fr, textvariable=author, width=24))
        fo = ttk.Frame(fr)
        ttk.Entry(fo, textvariable=folder, width=38).pack(side="left")
        ttk.Button(fo, text=T("Durchsuchen …"), command=lambda: folder.set(
            filedialog.askdirectory(parent=win, initialdir=folder.get()) or folder.get())).pack(side="left", padx=6)
        row(5, "Zielordner", fo)
        style = "Switch.TCheckbutton" if sv_ttk else "TCheckbutton"
        if tool:
            tool_w = ttk.Checkbutton(fr, text=T("Offizielles ImageToPAA aus den Arma 3 Tools benutzen"),
                                     variable=use_tool, style=style)
        else:
            tool_w = ttk.Label(fr, text=T("Arma 3 Tools nicht gefunden – .paa wird vom Ribbon Designer selbst "
                                          "erzeugt (DXT5)."), style="Hint.TLabel")
        tool_w.grid(row=6, column=1, sticky="w", pady=(2, 6))
        info = ttk.Label(fr, text="", style="Hint.TLabel", justify="left", wraplength=480)
        info.grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 12))

        def update():
            a3 = game.get() == "a3"
            keys = list(A.ARMA3_TARGETS if a3 else A.ENFUSION_TARGETS)
            fmts.clear()
            fmts.update({T(k): k for k in keys})
            cb.config(values=list(fmts))
            want = st.get("arma_fmt_" + game.get())
            fmt.set(T(want) if want in keys else T(keys[0]))
            for wdg in (tool_w,):
                wdg.grid() if a3 else wdg.grid_remove()
            info.config(text=T("Arma 3: .paa-Texturen, config.cpp (Mod), description.ext (Mission), squad.xml. "
                               "Größen sind Zweierpotenzen.") if a3 else
                        T("Arma Reforger / Arma 4: .tif und .png in Zweierpotenz-Größe – die Workbench macht daraus "
                          ".edds.") + "\n" + T("Arma 4 erscheint voraussichtlich 2027 und nutzt wie Reforger die "
                                               "Enfusion-Engine."))
        update()

        def go():
            target = fmts.get(fmt.get())
            if not folder.get() or not os.path.isdir(folder.get()):
                messagebox.showwarning(APP_TITLE, T("Bitte einen Zielordner wählen."), parent=win)
                return
            st.update(arma_game=game.get(), arma_prefix=prefix.get(), arma_author=author.get(),
                      arma_folder=folder.get(), **{"arma_fmt_" + game.get(): target})
            self._save_settings()
            win.destroy()
            self._export(lambda: self._arma_run(game.get(), what.get(), target, prefix.get().strip(),
                                                author.get().strip(), folder.get(), tool if use_tool.get() else None))

        btns = ttk.Frame(fr)
        btns.grid(row=8, column=0, columnspan=2, sticky="e")
        ttk.Button(btns, text=T("Exportieren"), style="Accent.TButton" if sv_ttk else "TButton",
                   command=go).pack(side="left")
        ttk.Button(btns, text=T("Abbrechen"), command=win.destroy).pack(side="left", padx=(8, 0))
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - win.winfo_height()) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        win.grab_set()
        return win

    def _arma_run(self, game, what, target, prefix, author, folder, tool):
        sizes = A.ARMA3_TARGETS if game == "a3" else A.ENFUSION_TARGETS
        q = 2 if sizes[target][0] <= 512 else 3
        if what == "rack":
            entries = [(T("Ribbon-Leiste"), render_rack(self.items, self._int(self.var_per_row, 3), cell_h=152 * q // 2,
                                                        gap=2))]
        else:
            items = self.items if what == "all" else [self.items[self.current]]
            entries = []
            for i, it in enumerate(items, 1):
                self.status.config(text=T("Exportiere {i}/{n} …").format(i=i, n=len(items)))
                self.update_idletasks()
                entries.append((it.get("name", "") or "Ribbon", render_item(it, q)))
        if game == "a3":
            root, done = A.export_arma3(entries, folder, target, prefix or CLAN_NAME, author, tool, save_png)
            text = A.README_ARMA3[i18n.LANG].format(addon=os.path.basename(root), prefix=A.safe_class(prefix or CLAN_NAME))
            name = "Arma 3"
        else:
            root, done = A.export_enfusion(entries, folder, target, prefix or CLAN_NAME, save_png)
            text = A.README_ENFUSION[i18n.LANG]
            name = "Arma Reforger / Arma 4"
        with open(os.path.join(root, T("LIESMICH.txt")), "w", encoding="utf-8") as fh:
            fh.write(text + f"\n\n{APP_TITLE} – {credit()} ({CLAN_URL})\n{made_by()}\n")
        self.status.config(text=T("Gespeichert: {path}").format(path=root))
        messagebox.showinfo(APP_TITLE, T("{n} Ribbons für {game} exportiert nach:\n{folder}\n\nAnleitung: "
                                         "LIESMICH.txt im Ordner.").format(n=len(done), game=name, folder=root))
        if sys.platform.startswith("win"):
            try:
                os.startfile(root)  # noqa: S606 – Explorer mit dem Ergebnis öffnen
            except OSError:
                pass

    # ------------------------------------------------------ Projekt
    def _ask_discard(self):
        if not self.dirty:
            return True
        r = messagebox.askyesnocancel(APP_TITLE, T("Änderungen am aktuellen Projekt vorher speichern?"))
        return r is not None and (not r or self.save_project())

    def _reset_history(self):
        self._undo.clear()
        self._redo.clear()
        self._last_state = self._state()
        self.dirty = False
        self._update_title()

    def new_project(self):
        if self._ask_discard():
            self.items = [self._localized(B.default_badge())]
            self.project_path = None
            self.current = 0
            self._refresh_list()
            self._select(0)
            self._reset_history()

    def open_project(self):
        if not self._ask_discard():
            return
        p = filedialog.askopenfilename(filetypes=[(T("Ribbon-Projekt"), "*.ribbons.json *.json")])
        if not p:
            return
        try:
            with open(p, encoding="utf-8") as fh:
                data = json.load(fh)
            items = data.get("items") or data.get("ribbons")
            assert isinstance(items, list) and items
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, T("Datei konnte nicht gelesen werden:\n{err}").format(err=exc))
            return
        fixed = []
        for it in items:
            t = it.get("type", "streifen")
            if t == "abzeichen":
                fixed.append(B.upgrade({**B.default_badge(), **it}))
            elif t == "bild":
                fixed.append(it)
            else:
                fixed.append(ribbon_item(it))
        self.items = fixed
        self.var_per_row.set(data.get("per_row", 3))
        self.project_path = p
        SEARCH_DIRS[:] = [os.path.dirname(p)]
        self.current = 0
        self._refresh_list()
        self._select(0)
        self._reset_history()

    def save_project(self, ask=False):
        p = self.project_path
        if ask or not p:
            p = filedialog.asksaveasfilename(defaultextension=".ribbons.json", initialfile="clan.ribbons.json",
                                             filetypes=[(T("Ribbon-Projekt"), "*.ribbons.json")])
        if not p:
            return False
        try:
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"version": 5, "per_row": self._int(self.var_per_row, 3), "items": self.items},
                          fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, T("Speichern fehlgeschlagen:\n{err}").format(err=exc))
            return False
        self.project_path = p
        SEARCH_DIRS[:] = [os.path.dirname(p)]
        self._reset_history()
        self.update_preview()
        return True


def main():
    try:
        RibbonDesigner().mainloop()
    except Exception:  # Fehler sichtbar machen statt still zu beenden
        import traceback
        text = traceback.format_exc()
        print(text, file=sys.stderr)
        try:
            log = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "fehler.txt")
            with open(log, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError:
            pass
        try:
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror(APP_TITLE, T("Das Programm konnte nicht starten:\n\n") + text[-1500:])
        except Exception:  # noqa: BLE001
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
