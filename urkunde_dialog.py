"""Fenster „Verleihungsurkunde“: Angaben eintragen, Vorschau ansehen, als PNG oder PDF speichern."""
from __future__ import annotations

import datetime
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

import badge_render as B
import fonts
import i18n
import papier
import urkunde
from form import Form
from i18n import T

DPI = {"png": 150, "pdf": 300}
KEEP = ("format", "paper", "texture", "gold_texture", "color", "logo", "clan", "title", "text", "signature", "role", "signed", "seal",
        "font_title", "font_name", "font_text", "font_signature")   # wird für die nächste Urkunde gemerkt
TRANSLATED = {"title": "Verleihungsurkunde", "role": "Clanführung",
              "text": "Für herausragende Leistungen und treuen Dienst\nwird das Ribbon „{ribbon}“ verliehen."}


def today():
    return datetime.date.today().strftime("%d.%m.%Y" if i18n.LANG == "de" else "%d %B %Y")


class UrkundeDialog(tk.Toplevel):
    def __init__(self, app, render, save_png, accent="TButton"):
        super().__init__(app)
        self.app, self.render, self.save_png = app, render, save_png
        self.title(T("Verleihungsurkunde"))
        self.geometry(f"1240x{min(820, self.winfo_screenheight() - 110)}")   # Knöpfe auch auf kleinen Bildschirmen sichtbar
        self.minsize(1080, 600)
        self.transient(app)
        self._job = None
        saved = app.settings.get("urkunde") or {}
        self.data = {**urkunde.defaults(), "clan": app.settings.get("arma_prefix", "EUDEF"),
                     **{k: T(v) for k, v in TRANSLATED.items()}, **{k: saved[k] for k in KEEP if k in saved},
                     "date": today(), "date_label": T("Datum")}

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        left.rowconfigure(1, weight=1)
        pick = ttk.Frame(left)
        pick.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(pick, text="Ribbon").pack(side="left", padx=(0, 10))
        self.combo = ttk.Combobox(pick, state="readonly", width=36,
                                  values=[f"{i + 1}.  {it.get('name', '')}" for i, it in enumerate(app.items)])
        self.combo.current(app.current)
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.schedule())

        nb = ttk.Notebook(left)
        nb.grid(row=1, column=0, sticky="nsew")
        self.form = f = Form(self.schedule)

        def tab(title):
            fr = ttk.Frame(nb, padding=16)
            nb.add(fr, text=f"  {T(title)}  ")
            return fr
        a = tab("Verleihung")
        f.add(a, 0, "rank", "Dienstgrad", "text", width=36)
        f.add(a, 1, "name", "Name", "text", width=36)
        ttk.Label(a, text=T("Text")).grid(row=2, column=0, sticky="nw", pady=5)
        self.text = tk.Text(a, width=38, height=7, wrap="word", font=("Segoe UI", 10), relief="flat", padx=8, pady=6,
                            highlightthickness=1, undo=True)
        dark = app.dark
        self.text.config(background="#2b2b2b" if dark else "#ffffff", foreground="#f0f0f0" if dark else "#1b1b1b",
                         insertbackground="#f0f0f0" if dark else "#1b1b1b",
                         highlightbackground="#4a4a4a" if dark else "#c8c8c8")
        self.text.grid(row=2, column=1, sticky="w", pady=5)
        self.text.insert("1.0", self.data["text"])
        self.text.edit_modified(False)
        self.text.bind("<<Modified>>", lambda e: self._text_changed())
        ttk.Label(a, text=T("{ribbon}, {name} und {dienstgrad} werden automatisch ersetzt."), style="Hint.TLabel").grid(
            row=3, column=1, sticky="w")
        f.add(a, 4, "date", "Datum", "text", width=20)
        f.add(a, 5, "signature", "Unterschrift von", "text", width=36)
        f.add(a, 6, "role", "Funktion", "text", width=36)
        f.add(a, 7, "signed", "Unterschrift einsetzen", "bool")
        f.add(a, 9, "font_signature", "Schrift Unterschrift", "font", values=fonts.HANDWRITING,
              sample=lambda: self.data["signature"])
        ttk.Label(a, text=T("Ausgeschaltet bleibt die Linie frei, um von Hand zu unterschreiben."),
                  style="Hint.TLabel").grid(row=8, column=1, sticky="w")
        g = tab("Gestaltung")
        f.add(g, 0, "clan", "Clanname", "text", width=36)
        f.add(g, 1, "logo", "Clan-Logo", "file")
        f.add(g, 2, "title", "Überschrift", "text", width=36)
        f.add(g, 3, "format", "Format", "combo", values=list(urkunde.FORMATS))
        f.add(g, 4, "paper", "Papier", "combo", values=list(papier.PAPERS))
        f.add(g, 5, "texture", "Papierstruktur", "float")
        f.add(g, 6, "gold_texture", "Struktur auf dem Gold", "float")
        f.add(g, 7, "color", "Rahmenfarbe", "color")
        f.add(g, 8, "seal", "Goldenes Siegel", "bool")
        for i, (key, label) in enumerate((("font_title", "Schrift Überschrift"), ("font_name", "Schrift Name"),
                                          ("font_text", "Schrift Text"))):
            f.add(g, 9 + i, key, label, "font", sample=lambda k=key[5:]: self.data.get(k, "").split("\n")[0])
        f.load(self.data)

        self.canvas = tk.Canvas(body, highlightthickness=0, background="#1f2126" if dark else "#d9dbe0")
        self.canvas.grid(row=0, column=1, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.schedule())
        btns = ttk.Frame(body)
        btns.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.info = ttk.Label(btns, text="", style="Hint.TLabel")
        self.info.pack(side="left")
        ttk.Button(btns, text=T("Schließen"), command=self.destroy).pack(side="right")
        ttk.Button(btns, text=T("⤓  Als PNG speichern …"), style=accent, command=lambda: self.save("png")).pack(
            side="right", padx=8)
        ttk.Button(btns, text=T("⤓  Als PDF speichern …"), style=accent, command=lambda: self.save("pdf")).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()

    # ------------------------------------------------------ Vorschau
    def _text_changed(self):
        if self.text.edit_modified():
            self.data["text"] = self.text.get("1.0", "end").rstrip("\n")
            self.text.edit_modified(False)
            self.schedule()

    def schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(200, self.update_preview)

    def image(self, s, quality):
        item = self.app.items[self.combo.current()]
        logo = B.open_image(self.data["logo"])
        if logo is not None:
            box = logo.getchannel("A").getbbox()
            logo = logo.crop(box) if box else None
        return urkunde.render(self.data, self.render(item, quality), item.get("name", ""), s, logo)

    def update_preview(self):
        self._job = None
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if cw < 50:
            return
        w, h = urkunde.FORMATS[self.data["format"]]
        try:
            s = min((cw - 32) / w, (ch - 32) / h)
            # doppelt so groß zeichnen und verkleinern, sonst wirkt kleine Schrift unruhig
            img = self.image(2 * s, 2).resize((round(w * s), round(h * s)), Image.LANCZOS)
        except Exception as exc:  # noqa: BLE001
            self.info.config(text=T("Fehler beim Zeichnen: {err}").format(err=exc))
            return
        self._tk = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self._tk)
        self.info.config(text=T("Das Logo wurde nicht gefunden oder ist kein Bild.")
                         if self.data["logo"].strip() and B.open_image(self.data["logo"]) is None else "")

    # ------------------------------------------------------ Speichern
    def _remember(self):
        keep = {k: self.data[k] for k in KEEP}
        for k, v in TRANSLATED.items():   # unveränderte Standardtexte folgen weiter der Sprache
            if keep[k] == T(v):
                del keep[k]
        if keep != self.app.settings.get("urkunde"):
            self.app.settings["urkunde"] = keep
            self.app._save_settings()

    def save(self, kind):
        item = self.app.items[self.combo.current()]
        name = " ".join(v for v in (T("Urkunde"), self.data["name"].strip(), item.get("name", "")) if v)
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension="." + kind, initialfile=self.app._safe(name) + "." + kind,
            filetypes=[(T("PNG-Bild") if kind == "png" else T("PDF-Dokument"), "*." + kind)])
        if not path:
            return
        self._remember()
        try:
            self.config(cursor="watch")
            self.info.config(text=T("Urkunde wird gespeichert …"))
            self.update_idletasks()
            img = self.image(DPI[kind] / 25.4, 3 if kind == "png" else 4)
            if kind == "png":
                self.save_png(img, path)
            else:
                urkunde.save_pdf(img, path, name, "Ribbon Designer – © 2026 sir_calcifer (Discord)", DPI["pdf"])
            self.info.config(text=T("Gespeichert: {path}").format(path=os.path.basename(path)))
        except Exception as exc:  # noqa: BLE001
            self.info.config(text="")
            messagebox.showerror(T("Verleihungsurkunde"), T("Export fehlgeschlagen:\n{err}").format(err=exc), parent=self)
        finally:
            self.config(cursor="")

    def destroy(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if hasattr(self, "form"):
            self._remember()
        super().destroy()
