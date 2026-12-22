"""Fenster „KI-Entwurf“: Beschreibung eingeben, Vorschläge ansehen, als normalen Eintrag übernehmen."""
from __future__ import annotations

import copy
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

import i18n
import ki
from i18n import T

CARD_W = 330
EXAMPLES = ("Sanitäter-Ribbon, rot-weiß, zwei Sterne", "Auszeichnung für den besten Hubschrauberpiloten",
            "Ribbon für 1000 Stunden Einsatz, sehr prunkvoll")


def _gb(n):
    text = f"{n / 1e9:.1f}"
    return (text.replace(".", ",") if i18n.LANG == "de" else text) + " GB"


class KIDialog(tk.Toplevel):
    def __init__(self, app, server, render, accent="TButton"):
        super().__init__(app)
        self.app, self.server, self.render, self.accent = app, server, render, accent
        self.title(T("KI-Entwurf"))
        self.geometry("1090x640")
        self.minsize(900, 560)
        self.transient(app)
        self.queue = queue.Queue()
        self.cancel = None        # threading.Event des laufenden Auftrags
        self.wish = ""
        self.cards = []
        self.body = ttk.Frame(self, padding=20)
        self.body.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        if self._model():
            self.show_main()
        else:
            self.show_setup()
        self._poll()

    # ------------------------------------------------------ Hilfen
    def _model(self):
        have = ki.installed_models()
        want = self.app.settings.get("ki_model")
        return want if want in have else (have[0] if have else None)

    def _clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _run(self, work):
        """work(cancel, emit) in einem eigenen Thread. emit(Funktion, *Werte) läuft danach im Fenster."""
        self.cancel = cancel = threading.Event()

        def emit(fn, *args):
            self.queue.put((cancel, fn, args))

        def run():
            try:
                work(cancel, emit)
                emit(self._finished, None)
            except ki.Cancelled:
                emit(self._finished, "")
            except ki.KIError as exc:
                emit(self._finished, T(str(exc)))
            except Exception as exc:  # noqa: BLE001 – z. B. keine Internetverbindung
                emit(self._finished, T("Fehler: {err}").format(err=exc))
        threading.Thread(target=run, daemon=True).start()

    def _poll(self):
        try:
            while True:
                cancel, fn, args = self.queue.get_nowait()
                if cancel is self.cancel:
                    fn(*args)
        except queue.Empty:
            pass
        self._poll_job = self.after(80, self._poll)

    def stop(self):
        if self.cancel:
            self.cancel.set()
            self.server.abort()

    def close(self):
        self.stop()
        self.destroy()

    def destroy(self):
        """Auch beim Sprachwechsel oder Beenden: laufenden Auftrag abbrechen."""
        self.stop()
        if getattr(self, "_poll_job", None):
            self.after_cancel(self._poll_job)
            self._poll_job = None
        super().destroy()

    # ------------------------------------------------------ Einrichtung
    def show_setup(self):
        self._clear()
        b, have = self.body, ki.installed_models()
        ttk.Label(b, text=T("Lokale KI einrichten"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(b, justify="left", wraplength=960, text=T(
            "Die KI macht aus einer Beschreibung einen Entwurf, den du danach normal bearbeiten kannst. Sie läuft nur auf "
            "deinem PC: Deine Texte und Ribbons verlassen ihn nicht, und es entstehen keine Kosten. Dafür wird einmalig ein "
            "Sprachmodell aus dem Internet geladen.")).pack(anchor="w", pady=(8, 16))
        self.var_model = tk.StringVar(value=self._model() or ki.recommended_model())
        for key, text in (("gross", "Groß: beste Entwürfe, für Grafikkarten ab 10 GB Speicher (z. B. RTX 4070)"),
                          ("klein", "Klein: für schwächere Grafikkarten oder ohne Grafikkarte, dann langsamer")):
            m = ki.MODELS[key]
            state = T("bereits geladen") if key in have else T("Download {size}").format(size=_gb(m["size"]))
            ttk.Radiobutton(b, value=key, variable=self.var_model,
                            text=f"{T(text)}\n{m['name']}  ·  {state}").pack(anchor="w", pady=5)
        self.bar = ttk.Progressbar(b, maximum=1000)
        self.info = ttk.Label(b, text="", style="Hint.TLabel", wraplength=960, justify="left")
        row = ttk.Frame(b)
        row.pack(anchor="w", pady=(16, 10))
        self.go_btn = ttk.Button(row, text=T("Laden und einrichten"), style=self.accent, command=self.start_install)
        self.go_btn.pack(side="left")
        self.stop_btn = ttk.Button(row, text=T("Abbrechen"), command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=8)
        if have:
            self.del_btn = ttk.Button(row, text=T("KI vom PC löschen"), command=self.remove)
            self.del_btn.pack(side="left")
            ttk.Button(row, text=T("Zurück"), command=lambda: self.cancel is None and self.show_main()).pack(
                side="left", padx=8)
        self.bar.pack(fill="x", pady=(4, 6))
        self.info.pack(anchor="w")
        ttk.Label(b, style="Hint.TLabel", wraplength=960, justify="left", text=T(
            "Geladen werden llama.cpp (MIT-Lizenz) von GitHub und Gemma 4 von Google (Apache-2.0-Lizenz) von Hugging Face.\n"
            "Speicherort: {path}").format(path=ki.data_dir())).pack(side="bottom", anchor="w")
        self._finish = self._install_done

    def start_install(self):
        key = self.var_model.get()
        self.go_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.info.config(text=T("Verbinde …"))

        def work(cancel, emit):
            last = [-1]

            def progress(step, done, total):
                p = int(done * 1000 / total) if total else 0
                if p != last[0]:
                    last[0] = p
                    emit(self._progress, step, done, total)
            ki.install(key, progress, cancel)
        self._run(work)

    def _progress(self, step, done, total):
        self.bar.config(value=done * 1000 / total if total else 0)
        self.info.config(text=T("Lade {name}: {done} von {total}").format(name=step, done=_gb(done), total=_gb(total)))

    def _install_done(self, error):
        self.go_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        if error is None:
            self.app.settings["ki_model"] = self.var_model.get()
            self.app._save_settings()
            self.show_main()
        else:
            self.info.config(text=error or T("Abgebrochen. Beim nächsten Mal geht der Download an dieser Stelle weiter."))

    def remove(self):
        if self.cancel is None and messagebox.askyesno(
                T("KI-Entwurf"), T("Alle KI-Dateien von diesem PC löschen? Deine Ribbons bleiben erhalten."), parent=self):
            self.server.stop()
            ki.uninstall()
            self.show_setup()

    # ------------------------------------------------------ Entwerfen
    def show_main(self):
        self._clear()
        self.cards = []
        b = self.body
        head = ttk.Frame(b)
        head.pack(fill="x")
        ttk.Label(head, text=T("Was für ein Ribbon soll es werden?"), style="Section.TLabel").pack(side="left")
        ttk.Button(head, text=T("KI-Modell …"), command=lambda: self.cancel is None and self.show_setup()).pack(side="right")
        self.text = tk.Text(b, height=3, wrap="word", font=("Segoe UI", 11), relief="flat", padx=10, pady=8,
                            highlightthickness=1, undo=True)
        dark = self.app.dark
        self.text.config(background="#2b2b2b" if dark else "#ffffff", foreground="#f0f0f0" if dark else "#1b1b1b",
                         insertbackground="#f0f0f0" if dark else "#1b1b1b",
                         highlightbackground="#4a4a4a" if dark else "#c8c8c8")
        self.text.pack(fill="x", pady=(8, 4))
        self.text.insert("1.0", self.wish)
        self.text.bind("<Control-Return>", lambda e: (self.generate(), "break")[1])
        ex = ttk.Frame(b)
        ex.pack(fill="x")
        ttk.Label(ex, text=T("Beispiele:"), style="Hint.TLabel").pack(side="left")
        for t in EXAMPLES:
            lab = ttk.Label(ex, text=T(t), style="Link.TLabel", cursor="hand2")
            lab.pack(side="left", padx=(10, 0))
            lab.bind("<Button-1>", lambda e, t=t: (self.text.delete("1.0", "end"), self.text.insert("1.0", T(t))))

        opt = ttk.Frame(b)
        opt.pack(fill="x", pady=(14, 0))
        self.kinds = {T("Bild-Ribbon"): "abzeichen", T("Ordensband"): "streifen"}
        self.var_kind = tk.StringVar(value=T("Bild-Ribbon"))
        self.styles = {T(s): s for s in ki.STYLES}
        self.var_style = tk.StringVar(value=T(ki.STYLES[0]))
        self.var_n = tk.StringVar(value="3")
        self.combos = []
        for label, var, values, width in (("Art", self.var_kind, list(self.kinds), 14),
                                          ("Stil", self.var_style, list(self.styles), 20),
                                          ("Vorschläge", self.var_n, ["1", "2", "3"], 4)):
            ttk.Label(opt, text=T(label)).pack(side="left", padx=(0, 6))
            cb = ttk.Combobox(opt, textvariable=var, values=values, state="readonly", width=width)
            cb.pack(side="left", padx=(0, 16))
            self.combos.append(cb)
        self.var_base = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt, text=T("Aktuellen Eintrag ändern statt neu entwerfen"), variable=self.var_base,
                        command=self._base_changed).pack(side="left")

        act = ttk.Frame(b)
        act.pack(fill="x", pady=(14, 8))
        self.go_btn = ttk.Button(act, text=T("✨  Entwerfen"), style=self.accent, command=self.generate)
        self.go_btn.pack(side="left")
        self.stop_btn = ttk.Button(act, text=T("Abbrechen"), command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=8)
        self.bar = ttk.Progressbar(act, mode="indeterminate", length=140)
        self.info = ttk.Label(act, style="Hint.TLabel", wraplength=640, justify="left", text=T(
            "„Gemischt“: Der erste Vorschlag bleibt nah an den Vorlagen, der dritte ist eine eigene Idee."))
        self.info.pack(side="left", padx=8)
        self.grid_fr = ttk.Frame(b)
        self.grid_fr.pack(fill="both", expand=True)
        self._finish = self._generate_done
        self.text.focus_set()

    def _base_changed(self):
        for cb in self.combos[:2]:
            cb.config(state="disabled" if self.var_base.get() else "readonly")

    def generate(self):
        if self.cancel is not None:
            return
        self.wish = wish = self.text.get("1.0", "end").strip()
        if not wish:
            self.info.config(text=T("Bitte zuerst beschreiben, was du dir vorstellst."))
            return
        base, kind = None, self.kinds[self.var_kind.get()]
        if self.var_base.get():
            base = copy.deepcopy(self.app.items[self.app.current])
            kind = base.get("type", "streifen")
            if kind not in ki.FIELDS:
                self.info.config(text=T("Fertige Bilder kann die KI nicht ändern. Bitte ein Bild-Ribbon oder Ordensband auswählen."))
                return
        model, style, n, lang = self._model(), self.styles[self.var_style.get()], int(self.var_n.get()), i18n.LANG
        if not model:
            self.show_setup()
            return
        for w in self.grid_fr.winfo_children():
            w.destroy()
        self.cards = []
        self.go_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.info.pack_forget()
        self.bar.pack(side="left", padx=8)
        self.info.pack(side="left", padx=8)
        self.bar.start(12)

        def work(cancel, emit):
            if not self.server.running(model):
                emit(self._status, T("Die KI wird gestartet. Das dauert beim ersten Mal etwas länger …"))
                self.server.start(model, cancel)
            done = []
            for i in range(n):
                emit(self._status, T("Vorschlag {i} von {n} entsteht …").format(i=i + 1, n=n))
                item, idea, missing = ki.propose(self.server, wish, kind, style, i, done, base, lang, cancel)
                done.append(item)
                emit(self._add_card, item, self.render(item, 1), idea, missing)
        self._run(work)

    def _status(self, text):
        self.info.config(text=text)

    def _add_card(self, item, img, idea, missing):
        c = len(self.cards)
        self.grid_fr.columnconfigure(c, weight=0)
        fr = ttk.Frame(self.grid_fr, padding=(0, 6, 14, 0))
        fr.grid(row=0, column=c, sticky="n")
        img = ImageTk.PhotoImage(img.resize((CARD_W, round(CARD_W * img.height / img.width)), Image.LANCZOS))
        pic = ttk.Label(fr, image=img, cursor="hand2")
        pic.image = img
        pic.pack(anchor="w")
        pic.bind("<Button-1>", lambda e: self.take(item))
        ttk.Label(fr, text=item["name"], style="Section.TLabel", wraplength=CARD_W).pack(anchor="w", pady=(8, 2))
        if idea:
            ttk.Label(fr, text=idea, style="Hint.TLabel", wraplength=CARD_W, justify="left").pack(anchor="w")
        if missing:
            ttk.Label(fr, text=T("Nicht möglich: {text}").format(text=missing), wraplength=CARD_W,
                      justify="left").pack(anchor="w", pady=(4, 0))
        ttk.Button(fr, text=T("＋ Übernehmen"), command=lambda: self.take(item)).pack(anchor="w", pady=(8, 0))
        self.cards.append(item)

    def take(self, item):
        """Vorschlag als neuen Eintrag in die Liste – der ursprüngliche Eintrag bleibt immer erhalten."""
        self.app.add_item(item)
        if self.cancel is None:
            self.info.config(text=T("„{name}“ ist jetzt in deiner Liste und normal bearbeitbar.").format(name=item["name"]))

    def _generate_done(self, error):
        self.bar.stop()
        self.bar.pack_forget()
        self.go_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        if error is None:
            self.info.config(text=T("Fertig. Klick auf „Übernehmen“ legt den Entwurf als neuen Eintrag an."))
        else:
            self.info.config(text=error or T("Abgebrochen."))

    def _finished(self, error):
        self.cancel = None
        self._finish(error)
