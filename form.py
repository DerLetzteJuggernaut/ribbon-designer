"""Eingabefelder, die direkt an ein Dict gebunden sind, und die Auswahl der Schriften."""
from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, filedialog, ttk

from PIL import Image, ImageDraw, ImageTk

import fonts
from i18n import T

try:
    import sv_ttk
except ImportError:
    sv_ttk = None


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
        elif kind == "font":
            var = tk.StringVar()
            w = ttk.Frame(parent)
            names = o.get("values") or [T(fonts.STANDARD), *fonts.GENERAL]
            ttk.Combobox(w, textvariable=var, values=names, state="readonly", width=20).pack(side="left")
            ttk.Button(w, text=T("Alle Schriften …"), command=lambda v=var, s=o.get("sample"): FontDialog(
                parent, v, s() if s else "")).pack(side="left", padx=6)
            hint = ttk.Label(w, text="", style="Hint.TLabel")
            hint.pack(side="left")
            var.trace_add("write", lambda *_, v=var, h=hint: h.config(
                text="" if v.get() == T(fonts.STANDARD) or fonts.available(v.get()) else T("fehlt auf diesem PC")))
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
                var.set(T(v) if kind == "combo" or v == fonts.STANDARD and kind == "font" else v)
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
            elif kind == "font" and v == T(fonts.STANDARD):
                v = fonts.STANDARD
            elif kind == "file" and v == T("(eingefügtes Bild)"):
                continue   # eingebettetes Bild unverändert lassen
            self.item[key] = v
        self.on_change()


class FontDialog(tk.Toplevel):
    """Alle Schriften mit Suche und Vorschau. Die Auswahl landet in var."""
    W, H = 460, 120

    def __init__(self, master, var, sample=""):
        super().__init__(master)
        self.var, self.sample = var, sample.strip()[:40] or T("Verdienst 1000 Stunden")
        self.title(T("Schrift wählen"))
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        fr = ttk.Frame(self, padding=16)
        fr.pack(fill="both", expand=True)
        top = ttk.Frame(fr)
        top.pack(fill="x")
        ttk.Label(top, text=T("Suchen")).pack(side="left", padx=(0, 8))
        self.query = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.query)
        ent.pack(side="left", fill="x", expand=True)
        self.query.trace_add("write", lambda *_: self.fill())
        mid = ttk.Frame(fr)
        mid.pack(fill="both", expand=True, pady=10)
        style = ttk.Style(self)
        self.fg = str(style.lookup("TLabel", "foreground")) or "#000000"
        self.bg = str(style.lookup("TFrame", "background")) or "#ffffff"
        self.box = tk.Listbox(mid, height=14, activestyle="none", exportselection=False, background=self.bg,
                              foreground=self.fg, selectbackground="#2f6fd6", selectforeground="#ffffff",
                              highlightthickness=1, relief="flat")
        sb = ttk.Scrollbar(mid, orient="vertical", command=self.box.yview)
        self.box.config(yscrollcommand=sb.set)
        self.box.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.pic = ttk.Label(fr)
        self.pic.pack()
        btns = ttk.Frame(fr)
        btns.pack(anchor="e", pady=(10, 0))
        ttk.Button(btns, text=T("Auswählen"), style="Accent.TButton" if sv_ttk else "TButton",
                   command=self.take).pack(side="left")
        ttk.Button(btns, text=T("Abbrechen"), command=self.destroy).pack(side="left", padx=(8, 0))
        self.names = [fonts.STANDARD, *fonts.BUNDLED, *fonts.system_fonts()]
        self.box.bind("<<ListboxSelect>>", lambda e: self.preview())
        self.box.bind("<Double-Button-1>", lambda e: self.take())
        ent.bind("<Down>", lambda e: self.box.focus_set())
        self.bind("<Return>", lambda e: self.take())
        self.bind("<Escape>", lambda e: self.destroy())
        self.fill()
        self.update_idletasks()
        m = master.winfo_toplevel()
        self.geometry(f"+{max(m.winfo_rootx() + (m.winfo_width() - self.winfo_width()) // 2, 0)}"
                      f"+{max(m.winfo_rooty() + (m.winfo_height() - self.winfo_height()) // 3, 0)}")
        ent.focus_set()
        self.before = self.grab_current()   # Fenster darunter, das danach wieder an der Reihe ist
        self.grab_set()

    def destroy(self):
        super().destroy()
        before, self.before = getattr(self, "before", None), None
        if before is not None and before.winfo_exists():
            before.grab_set()

    def fill(self):
        q = self.query.get().strip().lower()
        self.shown = [n for n in self.names if q in n.lower() or n == fonts.STANDARD and q in T(n).lower()]
        self.box.delete(0, "end")
        for n in self.shown:
            self.box.insert("end", T(n) if n == fonts.STANDARD else n)
        if self.shown:
            now = fonts.STANDARD if self.var.get() == T(fonts.STANDARD) else self.var.get()
            i = self.shown.index(now) if now in self.shown else 0
            self.box.selection_set(i)
            self.box.see(i)
        self.preview()

    def current(self):
        sel = self.box.curselection()
        return self.shown[sel[0]] if sel else None

    def preview(self):
        img = Image.new("RGB", (self.W, self.H), self.bg if self.bg.startswith("#") else "#ffffff")
        name = self.current()
        if name:
            size = 46
            font = fonts.load(name, size, self.sample)
            wide = font.getlength(self.sample)
            if wide > self.W - 20:
                font = fonts.load(name, size * (self.W - 20) / wide, self.sample)
            d = ImageDraw.Draw(img)
            x0, y0, x1, y1 = d.textbbox((0, 0), self.sample, font=font)
            d.text(((self.W - x0 - x1) / 2, (self.H - y0 - y1) / 2), self.sample, font=font,
                   fill=self.fg if self.fg.startswith("#") else "#000000")
        self._tk = ImageTk.PhotoImage(img)
        self.pic.config(image=self._tk)

    def take(self):
        name = self.current()
        if name:
            self.var.set(T(name) if name == fonts.STANDARD else name)
            self.destroy()
