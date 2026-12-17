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
import os
import sys
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox

from PIL import Image, ImageDraw, ImageTk

import ribbon_render as R
import badge_render as B

try:
    import sv_ttk  # modernes Windows-11-Design
except ImportError:  # läuft auch ohne, dann im Standard-Design
    sv_ttk = None

APP_TITLE = "Ribbon Designer"
APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(APP_DIR, "vorlagen")
SETTINGS = os.path.join(os.path.expanduser("~"), ".ribbon_designer.json")
TYPE_LABEL = {"streifen": "Ordensband", "abzeichen": "Bild-Ribbon", "bild": "Bild"}
CELL_W, CELL_H = 440, 152
THUMB_W, THUMB_H = 96, 33
FONT = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"


# ======================================================== Rendering
def item_type(item):
    return item.get("type", "streifen")


def resolve(path):
    if not path:
        return ""
    return path if os.path.isabs(path) else os.path.join(APP_DIR, path)


def render_item(item, quality=1):
    """quality: 1 = Vorschau, höher = Export."""
    t = item_type(item)
    if t == "abzeichen":
        return B.render_badge(item, scale=quality, base_dir=APP_DIR)
    if t == "bild":
        try:
            return Image.open(resolve(item.get("path", ""))).convert("RGBA")
        except OSError:
            return Image.new("RGBA", (CELL_W, CELL_H), (90, 0, 0, 255))
    return R.render_ribbon(item, scale=max(1, quality * 4))


def render_rack(items, per_row=3, cell_h=76, gap=2, background=None):
    """Leiste aus beliebigen Einträgen, alle in gleicher Zellgröße.
    Unvollständige Reihe oben mittig, erstes Element = höchster Rang."""
    cell_w = int(cell_h * CELL_W / CELL_H)
    q = max(1, min(3, round(cell_h / CELL_H + 0.49)))
    cells = [render_item(it, q).resize((cell_w, cell_h), Image.LANCZOS) for it in items]
    if not cells:
        return Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    per_row = max(1, int(per_row))
    n = len(cells)
    first = n % per_row or per_row
    rows = [cells[:first]]
    i = first
    while i < n:
        rows.append(cells[i:i + per_row])
        i += per_row
    W = per_row * cell_w + (per_row - 1) * gap
    H = len(rows) * cell_h + (len(rows) - 1) * gap
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0) if background is None else background)
    y = 0
    for row in rows:
        rw = len(row) * cell_w + (len(row) - 1) * gap
        x = (W - rw) // 2
        for im in row:
            out.alpha_composite(im, (x, y))
            x += cell_w + gap
        y += cell_h + gap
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
        ttk.Label(self, text="Klicken = auswählen · Ziehen = verschieben · Kante ziehen = Breite · "
                             "Doppelklick = Farbe", style="Hint.TLabel").grid(row=1, column=0, columnspan=2,
                                                                                sticky="w", pady=(4, 8))
        # ausgewählter Streifen
        sel = ttk.Frame(self)
        sel.grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Label(sel, text="Ausgewählt").pack(side="left", padx=(0, 8))
        self.swatch = tk.Label(sel, width=4, cursor="hand2", highlightthickness=1, highlightbackground="#888")
        self.swatch.pack(side="left", fill="y")
        self.swatch.bind("<Button-1>", lambda e: self.pick())
        self.hex = tk.StringVar()
        ent = ttk.Entry(sel, textvariable=self.hex, width=9)
        ent.pack(side="left", padx=6)
        ent.bind("<Return>", lambda e: self.set_hex())
        ent.bind("<FocusOut>", lambda e: self.set_hex())
        ttk.Label(sel, text="Breite").pack(side="left", padx=(10, 4))
        self.width = tk.StringVar()
        sp = ttk.Spinbox(sel, from_=1, to=400, textvariable=self.width, width=5, command=self.set_width)
        sp.pack(side="left")
        sp.bind("<Return>", lambda e: self.set_width())
        sp.bind("<FocusOut>", lambda e: self.set_width())
        # Schnellfarben
        pal = ttk.Frame(self)
        pal.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(pal, text="Schnellfarben").pack(side="left", padx=(0, 8))
        for c in PALETTE:
            l = tk.Label(pal, width=2, background=c, cursor="hand2", highlightthickness=1,
                         highlightbackground="#888")
            l.pack(side="left", padx=2)
            l.bind("<Button-1>", lambda e, c=c: self.set_color(c))
        # Aktionen
        act = ttk.Frame(self)
        act.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        for txt, cmd in (("＋ Links", lambda: self.insert(0)), ("＋ Rechts", lambda: self.insert(1)),
                         ("◀", lambda: self.move(-1)), ("▶", lambda: self.move(1)),
                         ("Löschen", self.delete), ("Gleich breit", self.equalize)):
            ttk.Button(act, text=txt, command=cmd, width=len(txt) + 2 if len(txt) > 1 else 3)\
                .pack(side="left", padx=2)
        ttk.Label(act, text="Muster").pack(side="left", padx=(14, 4))
        self.pattern = tk.StringVar(value="")
        cb = ttk.Combobox(act, textvariable=self.pattern, values=list(PATTERNS), state="readonly", width=15)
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
            t = c.create_text((a0 + b1) / 2, H / 2, text="gespiegelt (automatisch)", fill="#ffffff",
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
        c = colorchooser.askcolor(color=self.stripes[self.sel]["color"], title="Streifenfarbe wählen")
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
        pat = PATTERNS.get(self.pattern.get())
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
        self.item = None
        self.loading = False

    def add(self, parent, row, key, label, kind, **o):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 14))
        if kind == "combo":
            var = tk.StringVar()
            w = ttk.Combobox(parent, textvariable=var, values=o["values"], state="readonly",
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
                p = filedialog.askopenfilename(filetypes=[("Bilder", "*.png *.jpg *.jpeg *.gif *.bmp *.webp")])
                if p:
                    v.set(p)
            ttk.Button(w, text="Durchsuchen …", command=browse).pack(side="left", padx=6)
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
            try:
                var.set(v)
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
            self.item[key] = v
        self.on_change()


def section(parent, title):
    """Karte mit Überschrift."""
    f = ttk.Frame(parent, padding=(4, 4))
    ttk.Label(f, text=title, style="Section.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
    body = ttk.Frame(f)
    body.grid(row=1, column=0, columnspan=2, sticky="nw")
    return f, body


def tab(nb, title):
    fr = ttk.Frame(nb, padding=16)
    nb.add(fr, text=title)
    return fr


# ======================================================== Editoren
class StripeEditor(ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master)
        self.on_change = on_change
        self.item = None
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        t1 = tab(nb, "  Streifen  ")
        ttk.Label(t1, text="Von links nach rechts. Mit „Spiegeln“ gibst du nur die linke Hälfte ein, "
                           "der letzte Streifen ist dann die Mitte.", style="Hint.TLabel").pack(anchor="w", pady=(0, 8))
        self.stripes = StripeList(t1, on_change, max_width=20)
        self.stripes.pack(fill="x")
        self.mirror = tk.BooleanVar()
        ttk.Checkbutton(t1, text="Spiegeln", variable=self.mirror, command=self._mirror,
                        style="Switch.TCheckbutton" if sv_ttk else "TCheckbutton").pack(anchor="w", pady=8)
        t2 = tab(nb, "  Auflagen  ")
        self.form = Form(on_change)
        self.form.add(t2, 0, "device", "Auflage", "combo", values=R.DEVICE_TYPES)
        self.form.add(t2, 1, "count", "Anzahl", "int", lo=1, hi=5)
        self.form.add(t2, 2, "metal", "Metall", "combo", values=list(R.METALS))
        self.form.add(t2, 3, "frame", "Rahmen", "combo", values=R.FRAME_TYPES)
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
        self.form.load(item)


class BadgeEditor(ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master)
        self.form = f = Form(lambda: (self.stripes.redraw(), on_change()))
        nb = ttk.Notebook(self)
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

        k = tab(nb, "  Kranz  ")
        f.add(k, 0, "wreath", "Kranz anzeigen", "bool")
        f.add(k, 1, "wreath_style", "Form", "combo", values=B.WREATH_STYLES)
        f.add(k, 2, "wreath_metal", "Metall", "combo", values=list(B.METALS))
        f.add(k, 3, "wreath_size", "Größe", "float", lo=0.5, hi=1.3)
        f.add(k, 4, "wreath_y", "Höhe (±)", "int", lo=-60, hi=60, step=2)

        s = tab(nb, "  Sterne  ")
        f.add(s, 0, "stars", "Anzahl", "int", lo=0, hi=16)
        f.add(s, 1, "star_layout", "Anordnung", "combo", values=B.STAR_LAYOUTS)
        f.add(s, 2, "star_metal", "Metall", "combo", values=list(B.METALS))
        f.add(s, 3, "star_size", "Größe", "float", lo=0.4, hi=1.6)
        f.add(s, 4, "star_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(s, 5, "star_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)

        y = tab(nb, "  Symbol  ")
        f.add(y, 0, "symbol", "Art", "combo", values=B.SYMBOLS)
        f.add(y, 1, "symbol_crossed", "Gekreuzt (zweifach)", "bool")
        f.add(y, 2, "symbol_file", "Eigenes Bild", "file")
        f.add(y, 3, "symbol_tint", "Metall / Einfärben", "combo", values=B.TINTS)
        f.add(y, 4, "symbol_size", "Größe", "float", lo=0.2, hi=1.6)
        f.add(y, 5, "symbol_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(y, 6, "symbol_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)

        t = tab(nb, "  Text  ")
        f.add(t, 0, "text", "Text", "text")
        f.add(t, 1, "text_color", "Farbe", "color")
        f.add(t, 2, "text_size", "Größe", "float", lo=0.4, hi=2.5)
        f.add(t, 3, "text_pos", "Position", "combo", values=B.TEXT_POS)
        f.add(t, 4, "text_plate", "Hintergrund", "combo", values=B.TEXT_PLATES)

        x = tab(nb, "  Textur  ")
        f.add(x, 0, "texture", "Stoff", "combo", values=B.TEXTURES)
        f.add(x, 1, "fabric", "Stärke", "float")
        ttk.Label(x, text="Seide = feine Rippen wie echte Bänder · Grosgrain = grobe Rippen · Satin = glatt "
                          "mit Glanz\nSamt = weich und matt · Leinen = Kreuzgewebe · Köper = diagonale Bindung · "
                          "Glatt = ohne Struktur", style="Hint.TLabel").grid(row=2, column=0, columnspan=2,
                                                                              sticky="w", pady=(12, 0))

    def load(self, item):
        self.form.item = None
        self.stripes.bind_list(item["bg_stripes"], lambda: bool(item.get("bg_mirror", False)))
        self.form.load(item)


class ImageEditor(ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master, padding=16)
        self.on_change = on_change
        self.item = None
        ttk.Label(self, text="Fertiges Bild", style="Section.TLabel").pack(anchor="w")
        ttk.Label(self, text="Wird in der Leiste auf Ribbon-Größe gebracht und unverändert exportiert.",
                  style="Hint.TLabel").pack(anchor="w", pady=(2, 10))
        self.path = ttk.Label(self, text="")
        self.path.pack(anchor="w", pady=6)
        ttk.Button(self, text="Anderes Bild wählen …", command=self.choose).pack(anchor="w")

    def load(self, item):
        self.item = item
        self.path.config(text=item.get("path", ""))

    def choose(self):
        p = filedialog.askopenfilename(filetypes=[("Bilder", "*.png *.jpg *.jpeg")])
        if p and self.item is not None:
            self.item["path"] = p
            self.path.config(text=p)
            self.on_change()


# ======================================================== Hauptfenster
class RibbonDesigner(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1440x900")
        self.minsize(1100, 720)
        self.settings = self._load_settings()
        self.dark = self.settings.get("dark", True)
        self._apply_theme()
        self._set_icon()
        presets = B.presets()
        self.items: list[dict] = [copy.deepcopy(presets[n]) for n in
                                  ("Stunden 1000", "Kampfsanitäter", "Hervorragende Dienste", "Kampagne")]
        self.current = 0
        self.project_path = None
        self._job = None
        self._thumb_job = None
        self._loading_name = False
        self._thumbs = {}
        self._build_ui()
        self._refresh_list()
        self._select(0)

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
                json.dump({"dark": self.dark}, fh)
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
        if hasattr(self, "canvas"):
            self.update_preview()

    def toggle_theme(self):
        self.dark = not self.dark
        self._apply_theme()
        self._save_settings()
        self.theme_btn.config(text="☀  Hell" if self.dark else "☾  Dunkel")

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
        ttk.Label(head, text="   Ordensbänder und Bild-Ribbons für den Clan", style="Sub.TLabel").pack(side="left")
        self.theme_btn = ttk.Button(head, text="☀  Hell" if self.dark else "☾  Dunkel", command=self.toggle_theme)
        self.theme_btn.pack(side="right")

        bar = ttk.Frame(self, padding=(16, 0, 16, 8))
        bar.pack(fill="x")
        mb, mn = self._menu(bar, "＋  Neu")
        mn.add_command(label="Bild-Ribbon", command=lambda: self.add_item(B.default_badge()))
        mn.add_command(label="Ordensband", command=lambda: self.add_item({"type": "streifen", **R.default_ribbon()}))
        mn.add_separator()
        mn.add_command(label="Bild importieren …", command=self.import_image)
        mb.pack(side="left")

        mb, mt = self._menu(bar, "▦  Vorlagen")
        m_b = tk.Menu(mt, tearoff=False)
        for name, it in B.presets().items():
            m_b.add_command(label=name, command=lambda it=it: self.add_item(it))
        mt.add_cascade(label="Bild-Ribbons (bearbeitbar)", menu=m_b)
        m_s = tk.Menu(mt, tearoff=False)
        for name, it in R.PRESETS.items():
            m_s.add_command(label=name, command=lambda it=it: self.add_item({"type": "streifen", **it}))
        mt.add_cascade(label="Ordensbänder (bearbeitbar)", menu=m_s)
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
        mt.add_cascade(label="Fertige Entwürfe (Bilder)", menu=m_i)
        mb.pack(side="left", padx=6)

        mb, mp = self._menu(bar, "🗀  Projekt")
        mp.add_command(label="Neues Projekt", command=self.new_project)
        mp.add_command(label="Öffnen …", command=self.open_project)
        mp.add_command(label="Speichern", command=self.save_project)
        mp.add_command(label="Speichern unter …", command=lambda: self.save_project(True))
        mb.pack(side="left")

        acc = "Accent.TButton" if sv_ttk else "TButton"
        ttk.Button(bar, text="⤓  Leiste exportieren", style=acc, command=self.export_rack).pack(side="right")
        mb, me = self._menu(bar, "⤓  Export")
        me.add_command(label="Aktuellen Eintrag als PNG …", command=self.export_current)
        me.add_command(label="Alle Einträge einzeln als PNG …", command=self.export_all)
        me.add_command(label="Ribbon-Leiste als PNG …", command=self.export_rack)
        mb.pack(side="right", padx=6)
        self.var_cell = tk.StringVar(value="76")
        ttk.Combobox(bar, textvariable=self.var_cell, width=5, values=["32", "48", "76", "152", "304"])\
            .pack(side="right", padx=(0, 12))
        ttk.Label(bar, text="Leiste: Höhe je Ribbon (px)").pack(side="right", padx=(16, 6))
        self.var_q = tk.StringVar(value="3x (1320×456)")
        ttk.Combobox(bar, textvariable=self.var_q, state="readonly", width=14,
                     values=["1x (440×152)", "2x (880×304)", "3x (1320×456)"]).pack(side="right")
        ttk.Label(bar, text="Exportgröße").pack(side="right", padx=6)

        ttk.Separator(self).pack(fill="x")
        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True)

        # Seitenleiste
        side = ttk.Frame(body, padding=(12, 12, 6, 12))
        body.add(side, weight=0)
        ttk.Label(side, text="Einträge", style="Section.TLabel").pack(anchor="w")
        ttk.Label(side, text="Reihenfolge = Rang in der Leiste", style="Hint.TLabel").pack(anchor="w", pady=(0, 8))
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
        ttk.Label(side, text="Name").pack(anchor="w", pady=(10, 2))
        self.var_name = tk.StringVar()
        ttk.Entry(side, textvariable=self.var_name).pack(fill="x")
        self.var_name.trace_add("write", lambda *_: self._rename())
        btns = ttk.Frame(side)
        btns.pack(fill="x", pady=(10, 0))
        for i, (txt, cmd) in enumerate([("↑  Hoch", lambda: self.move(-1)), ("↓  Runter", lambda: self.move(1)),
                                        ("⧉  Kopieren", self.duplicate), ("🗑  Löschen", self.delete)]):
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
        ttk.Label(top, text="Vorschau", style="Section.TLabel").pack(side="left")
        self.var_view = tk.StringVar(value="Einzeln")
        seg = ttk.Frame(top)
        seg.pack(side="right")
        for txt, val in (("Aktueller Eintrag", "Einzeln"), ("Ribbon-Leiste", "Leiste")):
            ttk.Radiobutton(seg, text=txt, value=val, variable=self.var_view, command=self.update_preview,
                            style="Toggle.TButton" if sv_ttk else "TRadiobutton").pack(side="left", padx=2)
        self.var_per_row = tk.IntVar(value=3)
        ttk.Spinbox(top, from_=1, to=8, textvariable=self.var_per_row, width=4,
                    command=self.update_preview).pack(side="right", padx=(0, 16))
        ttk.Label(top, text="Pro Reihe").pack(side="right", padx=(0, 6))
        self.canvas = tk.Canvas(main, highlightthickness=0, height=330, background="#2c2e34")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.schedule())

        self.edit_box = ttk.Frame(main)
        self.edit_box.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        self.edit_box.columnconfigure(0, weight=1)
        self.editors = {
            "streifen": StripeEditor(self.edit_box, self.changed),
            "abzeichen": BadgeEditor(self.edit_box, self.changed),
            "bild": ImageEditor(self.edit_box, self.changed),
        }

        self.status = ttk.Label(self, text="", style="Hint.TLabel", padding=(16, 4))
        self.status.pack(fill="x", side="bottom")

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
        return f"  {i + 1}.  {it.get('name', '')}\n       {TYPE_LABEL[item_type(it)]}"

    def _refresh_list(self):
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
        self.current = max(0, min(idx, len(self.items) - 1))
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

    def add_item(self, template):
        it = copy.deepcopy(template)
        t = it.setdefault("type", "streifen")
        if t == "abzeichen":
            it = {**B.default_badge(), **it}
        elif t == "streifen":
            it = {**R.default_ribbon(), **it}
        self.items.append(it)
        self.current = len(self.items) - 1
        self._refresh_list()
        self._select(self.current)

    def import_image(self):
        p = filedialog.askopenfilename(filetypes=[("Bilder", "*.png *.jpg *.jpeg")])
        if p:
            self.add_item({"type": "bild", "name": os.path.splitext(os.path.basename(p))[0], "path": p})

    def duplicate(self):
        it = copy.deepcopy(self.items[self.current])
        it["name"] = it.get("name", "") + " (Kopie)"
        self.items.insert(self.current + 1, it)
        self.current += 1
        self._refresh_list()
        self._select(self.current)

    def delete(self):
        if len(self.items) <= 1:
            return
        if messagebox.askyesno(APP_TITLE, f"„{self.items[self.current].get('name', '')}“ löschen?"):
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

    # ------------------------------------------------------ Vorschau
    def changed(self):
        self.schedule()
        if self._thumb_job:
            self.after_cancel(self._thumb_job)
        self._thumb_job = self.after(600, self._update_row)

    def schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(150, self.update_preview)

    def _int(self, var, default):
        try:
            return max(1, int(var.get()))
        except (tk.TclError, ValueError):
            return default

    def update_preview(self):
        self._job = None
        if not self.items:
            return
        cw = max(self.canvas.winfo_width(), 200)
        ch = max(self.canvas.winfo_height(), 120)
        try:
            if self.var_view.get() == "Leiste":
                img = render_rack(self.items, self._int(self.var_per_row, 3), cell_h=60)
            else:
                img = render_item(self.items[self.current], 2 if ch > 300 else 1)
        except Exception as exc:  # noqa: BLE001
            self.status.config(text=f"Fehler beim Zeichnen: {exc}")
            return
        f = min((cw - 60) / img.width, (ch - 50) / img.height, 3.0)
        if abs(f - 1) > 0.03:
            img = img.resize((max(int(img.width * f), 1), max(int(img.height * f), 1)), Image.LANCZOS)
        bg = checker(cw, ch, self.dark).convert("RGBA")
        # weicher Schatten unter dem Ribbon
        x0, y0 = (cw - img.width) // 2, (ch - img.height) // 2
        sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([x0 + 4, y0 + 8, x0 + img.width + 4, y0 + img.height + 8],
                                     fill=(0, 0, 0, 120))
        from PIL import ImageFilter
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        bg.alpha_composite(img, (x0, y0))
        self._tk = ImageTk.PhotoImage(bg)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self._tk, anchor="nw")
        name = os.path.basename(self.project_path) if self.project_path else "nicht gespeichert"
        it = self.items[self.current]
        self.status.config(text=f"{len(self.items)} Einträge   ·   Projekt: {name}   ·   "
                                f"Ausgewählt: {it.get('name', '')} ({TYPE_LABEL[item_type(it)]})")

    # ------------------------------------------------------ Export
    def _quality(self):
        try:
            return int(self.var_q.get()[0])
        except ValueError:
            return 3

    @staticmethod
    def _safe(name):
        return "".join(c if c.isalnum() or c in "-_ " else "_" for c in name).strip() or "ribbon"

    def export_current(self):
        it = self.items[self.current]
        p = filedialog.asksaveasfilename(defaultextension=".png",
                                         initialfile=self._safe(it.get("name", "")) + ".png",
                                         filetypes=[("PNG-Bild", "*.png")])
        if p:
            render_item(it, self._quality()).save(p)
            self.status.config(text=f"Gespeichert: {p}")

    def export_all(self):
        folder = filedialog.askdirectory(title="Ordner für die PNG-Dateien")
        if not folder:
            return
        for i, it in enumerate(self.items, 1):
            render_item(it, self._quality()).save(
                os.path.join(folder, f"{i:02d}_{self._safe(it.get('name', ''))}.png"))
        self.status.config(text=f"{len(self.items)} Dateien gespeichert in {folder}")

    def export_rack(self):
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile="ribbon_leiste.png",
                                         filetypes=[("PNG-Bild", "*.png")])
        if p:
            cell = self._int(self.var_cell, 76)
            render_rack(self.items, self._int(self.var_per_row, 3), cell_h=cell, gap=max(1, cell // 30)).save(p)
            self.status.config(text=f"Gespeichert: {p}")

    # ------------------------------------------------------ Projekt
    def new_project(self):
        if messagebox.askyesno(APP_TITLE, "Neues Projekt beginnen? Nicht gespeicherte Änderungen gehen verloren."):
            self.items = [B.default_badge()]
            self.project_path = None
            self.current = 0
            self._refresh_list()
            self._select(0)

    def open_project(self):
        p = filedialog.askopenfilename(filetypes=[("Ribbon-Projekt", "*.ribbons.json *.json")])
        if not p:
            return
        try:
            with open(p, encoding="utf-8") as fh:
                data = json.load(fh)
            items = data.get("items") or data.get("ribbons")
            assert isinstance(items, list) and items
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, f"Datei konnte nicht gelesen werden:\n{exc}")
            return
        fixed = []
        for it in items:
            t = it.get("type", "streifen")
            if t == "abzeichen":
                fixed.append({**B.default_badge(), **it})
            elif t == "bild":
                fixed.append(it)
            else:
                fixed.append({**R.default_ribbon(), "type": "streifen", **it})
        self.items = fixed
        self.var_per_row.set(data.get("per_row", 3))
        self.project_path = p
        self.current = 0
        self._refresh_list()
        self._select(0)

    def save_project(self, ask=False):
        p = self.project_path
        if ask or not p:
            p = filedialog.asksaveasfilename(defaultextension=".ribbons.json", initialfile="clan.ribbons.json",
                                             filetypes=[("Ribbon-Projekt", "*.ribbons.json")])
        if not p:
            return
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"version": 3, "per_row": self._int(self.var_per_row, 3), "items": self.items},
                      fh, ensure_ascii=False, indent=2)
        self.project_path = p
        self.update_preview()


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
            messagebox.showerror(APP_TITLE, "Das Programm konnte nicht starten:\n\n" + text[-1500:])
        except Exception:  # noqa: BLE001
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
