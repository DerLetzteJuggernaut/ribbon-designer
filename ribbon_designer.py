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
class StripeList(ttk.Frame):
    """Bearbeitbare Liste von Streifen {color, width}."""

    def __init__(self, master, on_change, max_width=40):
        super().__init__(master)
        self.on_change = on_change
        self.max_width = max_width
        self.stripes: list = []
        holder = ttk.Frame(self)
        holder.pack(fill="x")
        self.cv = tk.Canvas(holder, highlightthickness=0, borderwidth=0, height=10)
        self.sb = ttk.Scrollbar(holder, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=self.sb.set)
        self.cv.pack(side="left")
        self.rows = ttk.Frame(self.cv)
        self.cv.create_window((0, 0), window=self.rows, anchor="nw")
        self.rows.bind("<Configure>", lambda e: self._fit())
        self.cv.bind("<Enter>", lambda e: self.cv.bind_all("<MouseWheel>", self._wheel))
        self.cv.bind("<Leave>", lambda e: self.cv.unbind_all("<MouseWheel>"))
        ttk.Button(self, text="＋  Streifen hinzufügen", command=self.add).pack(anchor="w", pady=(8, 0))

    MAX_H = 225

    def _fit(self):
        w, h = self.rows.winfo_reqwidth(), self.rows.winfo_reqheight()
        try:
            bg = ttk.Style().lookup("TFrame", "background")
            self.cv.configure(background=bg)
        except tk.TclError:
            pass
        self.cv.configure(width=w, height=min(h, self.MAX_H), scrollregion=(0, 0, w, h))
        if h > self.MAX_H:
            self.sb.pack(side="left", fill="y", padx=(4, 0))
        else:
            self.sb.pack_forget()

    def _wheel(self, e):
        self.cv.yview_scroll(int(-e.delta / 120), "units")

    def bind_list(self, stripes):
        self.stripes = stripes
        self.rebuild()

    def rebuild(self):
        for w in self.rows.winfo_children():
            w.destroy()
        for i, st in enumerate(self.stripes):
            sw = tk.Label(self.rows, width=3, background=st["color"], relief="flat", cursor="hand2",
                          highlightthickness=1, highlightbackground="#888")
            sw.grid(row=i, column=0, padx=(0, 6), pady=3, sticky="ns")
            sw.bind("<Button-1>", lambda e, i=i: self.pick(i))
            ent = ttk.Entry(self.rows, width=9)
            ent.insert(0, st["color"])
            ent.grid(row=i, column=1, padx=2)
            ent.bind("<FocusOut>", lambda e, i=i, w=ent: self.set_hex(i, w.get()))
            ent.bind("<Return>", lambda e, i=i, w=ent: self.set_hex(i, w.get()))
            var = tk.IntVar(value=st["width"])
            ttk.Spinbox(self.rows, from_=1, to=self.max_width, textvariable=var, width=4)\
                .grid(row=i, column=2, padx=4)
            var.trace_add("write", lambda *_, i=i, v=var: self.set_width(i, v))
            for c, (txt, cmd) in enumerate((("↑", lambda i=i: self.move(i, -1)),
                                            ("↓", lambda i=i: self.move(i, 1)),
                                            ("✕", lambda i=i: self.delete(i)))):
                ttk.Button(self.rows, text=txt, width=3, command=cmd).grid(row=i, column=3 + c, padx=1)

    def set_hex(self, i, val):
        val = val.strip()
        if not val.startswith("#"):
            val = "#" + val
        if len(val) != 7 or i >= len(self.stripes):
            return
        try:
            int(val[1:], 16)
        except ValueError:
            return
        if self.stripes[i]["color"] != val.lower():
            self.stripes[i]["color"] = val.lower()
            self.rebuild()
            self.on_change()

    def set_width(self, i, var):
        try:
            v = int(var.get())
        except (tk.TclError, ValueError):
            return
        if i < len(self.stripes):
            self.stripes[i]["width"] = max(1, v)
            self.on_change()

    def pick(self, i):
        c = colorchooser.askcolor(color=self.stripes[i]["color"], title="Farbe wählen")
        if c and c[1]:
            self.stripes[i]["color"] = c[1]
            self.rebuild()
            self.on_change()

    def add(self):
        if len(self.stripes) < 16:
            self.stripes.append({"color": "#ffffff", "width": 1})
            self.rebuild()
            self.on_change()

    def delete(self, i):
        if len(self.stripes) > 1:
            self.stripes.pop(i)
            self.rebuild()
            self.on_change()

    def move(self, i, d):
        j = i + d
        if 0 <= j < len(self.stripes):
            self.stripes[i], self.stripes[j] = self.stripes[j], self.stripes[i]
            self.rebuild()
            self.on_change()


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
        ttk.Label(t1, text="Von außen nach innen. Spiegeln macht das Band symmetrisch, der letzte Streifen "
                           "ist dann die Mitte.", style="Hint.TLabel").pack(anchor="w", pady=(0, 8))
        self.stripes = StripeList(t1, on_change, max_width=20)
        self.stripes.pack(anchor="w")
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
            self.on_change()

    def load(self, item):
        self.item = item
        self.mirror.set(item.get("mirror", True))
        self.stripes.bind_list(item["stripes"])
        self.form.load(item)


class BadgeEditor(ttk.Frame):
    def __init__(self, master, on_change):
        super().__init__(master)
        self.form = f = Form(on_change)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        g = tab(nb, "  Grund  ")
        left, right = ttk.Frame(g), ttk.Frame(g)
        left.grid(row=0, column=0, sticky="nw", padx=(0, 30))
        right.grid(row=0, column=1, sticky="nw")
        ttk.Label(left, text="Streifen", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        self.stripes = StripeList(left, on_change)
        self.stripes.pack(anchor="w")
        f.add(right, 0, "bg_vertical", "Senkrechte Streifen", "bool")
        f.add(right, 1, "bg_mirror", "Spiegeln", "bool")
        f.add(right, 2, "bg_effect", "Effekt", "combo", values=B.BG_EFFECTS)
        f.add(right, 3, "bg_vignette", "Abdunklung am Rand", "float")

        r = tab(nb, "  Rand  ")
        f.add(r, 0, "edge_color", "Farbe", "color")
        f.add(r, 1, "edge_width", "Breite (% je Seite)", "int", lo=0, hi=20)
        f.add(r, 2, "edge_black", "Schwarze Linie", "bool")
        f.add(r, 3, "edge_gold", "Goldene Linie", "bool")
        f.add(r, 4, "gold_bars", "Goldleisten oben/unten", "bool")

        k = tab(nb, "  Kranz  ")
        f.add(k, 0, "wreath", "Eichenlaubkranz", "bool")
        f.add(k, 1, "wreath_metal", "Metall", "combo", values=list(B.METALS))
        f.add(k, 2, "wreath_size", "Größe", "float", lo=0.5, hi=1.3)
        f.add(k, 3, "wreath_y", "Höhe (±)", "int", lo=-60, hi=60, step=2)

        s = tab(nb, "  Sterne  ")
        f.add(s, 0, "stars", "Anzahl", "int", lo=0, hi=16)
        f.add(s, 1, "star_layout", "Anordnung", "combo", values=B.STAR_LAYOUTS)
        f.add(s, 2, "star_metal", "Metall", "combo", values=list(B.METALS))
        f.add(s, 3, "star_size", "Größe", "float", lo=0.4, hi=1.6)
        f.add(s, 4, "star_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(s, 5, "star_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)

        y = tab(nb, "  Symbol  ")
        f.add(y, 0, "symbol", "Art", "combo", values=B.SYMBOLS)
        f.add(y, 1, "symbol_file", "Eigenes Bild", "file")
        f.add(y, 2, "symbol_tint", "Einfärben", "combo", values=B.TINTS)
        f.add(y, 3, "symbol_size", "Größe", "float", lo=0.2, hi=1.4)
        f.add(y, 4, "symbol_x", "Versatz waagerecht", "int", lo=-200, hi=200, step=2)
        f.add(y, 5, "symbol_y", "Versatz senkrecht", "int", lo=-70, hi=70, step=2)

        t = tab(nb, "  Text  ")
        f.add(t, 0, "text", "Text", "text")
        f.add(t, 1, "text_color", "Farbe", "color")
        f.add(t, 2, "text_size", "Größe", "float", lo=0.4, hi=2.5)
        f.add(t, 3, "text_pos", "Position", "combo", values=B.TEXT_POS)

        x = tab(nb, "  Textur  ")
        f.add(x, 0, "texture", "Stoff", "combo", values=B.TEXTURES)
        f.add(x, 1, "fabric", "Stärke", "float")
        ttk.Label(x, text="Seide = feine Rippen wie echte Bänder · Grosgrain = grobe Rippen · Satin = glatt "
                          "mit Glanz\nSamt = weich und matt · Leinen = Kreuzgewebe · Köper = diagonale Bindung · "
                          "Glatt = ohne Struktur", style="Hint.TLabel").grid(row=2, column=0, columnspan=2,
                                                                              sticky="w", pady=(12, 0))

    def load(self, item):
        self.form.item = None
        self.stripes.bind_list(item["bg_stripes"])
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
            for fn in sorted(os.listdir(TEMPLATE_DIR)):
                if fn.lower().endswith(".png"):
                    label = fn[:-4].replace("Ribbon_", "").replace("_Stoff", "").replace("_", " ")
                    m_i.add_command(label=label, command=lambda fn=fn, label=label: self.add_item(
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
