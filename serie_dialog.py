"""Fenster „Serie“: aus dem aktuellen Eintrag mehrere Stufen erzeugen, mit Vorschau."""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import colorchooser, ttk

from PIL import Image, ImageTk

import serie
from i18n import T

THUMB_W = 214


def base_name(name):
    """„Ausbilder Stufe 1“ → „Ausbilder“, „Stunden 100“ → „Stunden“"""
    return re.sub(r"\s*\b(Stufe|Level)?\s*\d*\s*$", "", name, flags=re.I) or name


class SerieDialog(tk.Toplevel):
    def __init__(self, app, source, render, accent="TButton"):
        super().__init__(app)
        self.app, self.source, self.render = app, source, render
        self.title(T("Serie erzeugen"))
        self.geometry("1180x660")
        self.minsize(1000, 620)
        self.transient(app)
        self.items, self._job = [], None
        base = base_name(source.get("name", "") or "Ribbon")
        self.base = base
        self.steps = tk.StringVar(value="3")
        self.name = tk.StringVar(value=f"{base} {T('Stufe {stufe}')}")
        self.values = tk.StringVar()
        self.stars = tk.BooleanVar(value=True)
        self.stars_from = tk.StringVar(value="1")
        self.stars_step = tk.StringVar(value="1")
        self.metal = tk.BooleanVar()
        self.text = tk.BooleanVar()
        self.text_pattern = tk.StringVar(value=T("{wert}"))
        self.lines = tk.BooleanVar()
        self.lines_color = tk.StringVar(value="#d4af37")
        self.layout = tk.BooleanVar()
        self.replace = tk.BooleanVar()

        body = ttk.Frame(self, padding=20)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nw", padx=(0, 24))
        self.grid_fr = ttk.Frame(body)
        self.grid_fr.grid(row=0, column=1, sticky="nsew")

        ttk.Label(left, text=T("Serie aus „{name}“").format(name=source.get("name", "")), style="Section.TLabel",
                  wraplength=420).grid(row=0, column=0, columnspan=2, sticky="w")
        quick = ttk.Frame(left)
        quick.grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 12))
        for text, cmd in (("Stufe 1–5", self.preset_levels), ("Bronze, Silber, Gold", self.preset_metal),
                          ("Stunden", self.preset_hours)):
            ttk.Button(quick, text=T(text), command=cmd).pack(side="left", padx=(0, 6))

        def label(r, text):
            ttk.Label(left, text=T(text)).grid(row=r, column=0, sticky="w", pady=5, padx=(0, 14))

        def hint(r, text):
            ttk.Label(left, text=T(text), style="Hint.TLabel", wraplength=300, justify="left").grid(
                row=r, column=1, sticky="w", pady=(0, 6))

        label(2, "Anzahl")
        ttk.Spinbox(left, from_=1, to=serie.MAX_STEPS, textvariable=self.steps, width=5).grid(row=2, column=1, sticky="w")
        label(3, "Werte je Stufe")
        ttk.Entry(left, textvariable=self.values, width=36).grid(row=3, column=1, sticky="w")
        hint(4, "Freiwillig, mit Komma getrennt, z. B. 100, 200, 300")
        label(5, "Name")
        ttk.Entry(left, textvariable=self.name, width=36).grid(row=5, column=1, sticky="w")
        hint(6, "{stufe} = 1, 2, 3 · {römisch} = I, II, III · {wert} = Wert der Stufe")

        ttk.Label(left, text=T("Was ändert sich je Stufe?"), style="Section.TLabel").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(8, 4))

        def option(r, text, var):
            ttk.Checkbutton(left, text=T(text), variable=var, command=self._structure_changed).grid(
                row=r, column=0, sticky="w", pady=5, padx=(0, 14))
            f = ttk.Frame(left)
            f.grid(row=r, column=1, sticky="w")
            return f

        f = option(8, "Sterne", self.stars)
        ttk.Label(f, text=T("ab")).pack(side="left")
        ttk.Spinbox(f, from_=0, to=16, textvariable=self.stars_from, width=4).pack(side="left", padx=6)
        ttk.Label(f, text=T("je Stufe +")).pack(side="left", padx=(6, 0))
        ttk.Spinbox(f, from_=0, to=5, textvariable=self.stars_step, width=4).pack(side="left", padx=6)
        ttk.Label(option(9, "Metall", self.metal), text=T("Bronze → Silber → Gold")).pack(side="left")
        ttk.Entry(option(10, "Text", self.text), textvariable=self.text_pattern, width=22).pack(side="left")
        f = option(11, "Zierlinien", self.lines)
        self.swatch = tk.Label(f, width=4, cursor="hand2", background=self.lines_color.get(), highlightthickness=1,
                               highlightbackground="#888")
        self.swatch.pack(side="left", fill="y")
        self.swatch.bind("<Button-1>", lambda e: self.pick())
        ttk.Label(f, text=T("ersetzen die Streifen des Grundes"), style="Hint.TLabel").pack(side="left", padx=8)
        ttk.Separator(left).grid(row=12, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Checkbutton(left, text=T("Größe und Lage der Elemente automatisch anpassen"), variable=self.layout).grid(
            row=13, column=0, columnspan=2, sticky="w", pady=3)
        ttk.Checkbutton(left, text=T("Ausgangs-Eintrag durch die Serie ersetzen"), variable=self.replace).grid(
            row=14, column=0, columnspan=2, sticky="w", pady=3)
        btns = ttk.Frame(body)
        btns.grid(row=1, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.go_btn = ttk.Button(btns, style=accent, command=self.take)
        self.go_btn.pack(side="left")
        ttk.Button(btns, text=T("Abbrechen"), command=self.destroy).pack(side="left", padx=(8, 0))

        self._structure_changed()
        for v in (self.steps, self.name, self.stars_from, self.stars_step, self.text_pattern, self.lines_color, self.layout):
            v.trace_add("write", lambda *_: self.schedule())
        self.values.trace_add("write", lambda *_: self._values_changed())
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_preview()
        self.grab_set()

    # ------------------------------------------------------ Schnellwahl
    def _set(self, steps, name, values="", stars=False, metal=False, text=False, lines=False):
        self.values.set(values)
        self.steps.set(str(steps))
        self.name.set(f"{self.base} {T(name)}")
        for var, v in ((self.stars, stars), (self.metal, metal), (self.text, text), (self.lines, lines)):
            var.set(v)
        self.stars_from.set("1")
        self.stars_step.set("1")
        self._structure_changed()

    def preset_levels(self):
        self._set(5, "Stufe {stufe}", stars=True)

    def preset_metal(self):
        self._set(3, "{wert}", values=", ".join(T(m) for m in serie.METALS), metal=True)

    def preset_hours(self):
        self._set(5, "{wert}", values="100, 200, 300, 400, 500", lines=True)

    # ------------------------------------------------------ Eingaben
    def pick(self):
        c = colorchooser.askcolor(color=self.lines_color.get(), title=T("Farbe"), parent=self)
        if c and c[1]:
            self.swatch.config(background=c[1])
            self.lines_color.set(c[1])

    def _values_changed(self):
        n = len(serie.split_values(self.values.get()))
        if n > 1:
            self.steps.set(str(min(n, serie.MAX_STEPS)))
        self.schedule()

    def _structure_changed(self):
        """Kommt ein Element neu dazu, wird die automatische Anordnung vorgeschlagen."""
        self.layout.set(serie.needs_layout(self.source, {"stars": self.stars.get(), "text": self.text.get()}))
        self.schedule()

    @staticmethod
    def _num(var, default):
        try:
            return int(float(var.get()))
        except ValueError:
            return default

    def options(self):
        return {"steps": self._num(self.steps, 1), "name": self.name.get(), "values": serie.split_values(self.values.get()),
                "stars": self.stars.get(), "stars_from": self._num(self.stars_from, 1),
                "stars_step": self._num(self.stars_step, 1), "metal": self.metal.get(), "text": self.text.get(),
                "text_pattern": self.text_pattern.get(), "lines": self.lines.get(), "lines_color": self.lines_color.get(),
                "layout": self.layout.get()}

    # ------------------------------------------------------ Vorschau
    def schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(250, self.update_preview)

    def update_preview(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self.items = serie.make(self.source, self.options())
        for w in self.grid_fr.winfo_children():
            w.destroy()
        for i, it in enumerate(self.items):
            img = self.render(it, 1)
            img = ImageTk.PhotoImage(img.resize((THUMB_W, round(THUMB_W * img.height / img.width)), Image.LANCZOS))
            fr = ttk.Frame(self.grid_fr, padding=(0, 0, 12, 12))
            fr.grid(row=i // 3, column=i % 3, sticky="nw")
            pic = ttk.Label(fr, image=img)
            pic.image = img
            pic.pack(anchor="w")
            ttk.Label(fr, text=it["name"], wraplength=THUMB_W).pack(anchor="w", pady=(4, 0))
        self.go_btn.config(text=T("＋ {n} Ribbons in die Liste").format(n=len(self.items)))

    def take(self):
        self.update_preview()   # letzte Eingabe könnte noch auf die Vorschau warten
        self.app.add_series(self.source, self.items, self.replace.get())
        self.destroy()

    def destroy(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()
