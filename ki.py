"""Lokale KI: macht aus einer Beschreibung einen normal bearbeitbaren Entwurf.

Alles läuft auf dem eigenen PC. Auf Wunsch werden einmalig geladen:
  * llama.cpp (Programm, das Sprachmodelle ausführt; MIT-Lizenz) von GitHub
  * Gemma 4 (Sprachmodell von Google; Apache-2.0-Lizenz) von Hugging Face
Beide Dateien sind auf eine feste Version mit Prüfsumme festgelegt.

Das Modell wählt nur aus, was der Ribbon Designer kann (Farben, Streifen, Kranz, Sterne, Symbol, Text).
Größe und Lage der Elemente rechnet layout() aus, weil Sprachmodelle darin schlecht sind.
Dieses Modul kommt ohne Fenster aus, die Oberfläche steht in ki_dialog.py.
"""
from __future__ import annotations

import atexit
import copy
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

import badge_render as B
import ribbon_render as R

WIN = sys.platform.startswith("win")
RUNTIME_VERSION = "b13580"
RUNTIME = {
    "url": f"https://github.com/ggml-org/llama.cpp/releases/download/{RUNTIME_VERSION}/"
           f"llama-{RUNTIME_VERSION}-bin-win-vulkan-x64.zip",
    "sha256": "e2bae246029461e57577ca994cb8f97f0c28fbd65d27d6bfa61439826c809e8f",
}
_HF = "https://huggingface.co/unsloth/{repo}/resolve/{rev}/{file}"
MODELS = {
    "gross": {
        "name": "Gemma 4 12B", "size": 6716356800, "file": "gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",
        "repo": "gemma-4-12B-it-qat-GGUF", "rev": "980b060c40a8539ac159e0501a3e0f66a6365af3",
        "sha256": "90fd44e29e0d7cffeb0fd00dc73cfdab9ed0b0e95306ecf7821ea634c940c370"},
    "klein": {
        "name": "Gemma 4 E4B", "size": 4215695776, "file": "gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf",
        "repo": "gemma-4-E4B-it-qat-GGUF", "rev": "8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265",
        "sha256": "df0fd4ee07072c607c29a0a1cb4f98918426cca12f45a2776bdd6ee6d09a4de3"},
}
IDLE_SECONDS = 300   # danach gibt der Server den Grafikspeicher frei (z. B. zum Spielen)


class Cancelled(Exception):
    """Vom Benutzer abgebrochen."""


class KIError(Exception):
    """Fehler mit verständlichem Text (deutsch, wird in der Oberfläche übersetzt)."""


# ------------------------------------------------------------ Dateien und Download
def data_dir():
    base = os.environ.get("LOCALAPPDATA") if WIN else os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base or os.path.expanduser("~"), "RibbonDesigner", "ki")


def model_path(key):
    return os.path.join(data_dir(), MODELS[key]["file"])


def server_path():
    """llama-server: unter Windows der heruntergeladene, sonst ein installierter."""
    if WIN:
        return os.path.join(data_dir(), "llama-" + RUNTIME_VERSION, "llama-server.exe")
    return shutil.which("llama-server") or ""


def installed_models():
    """Vollständig geladene Modelle. Unfertige Downloads heißen „….part“ und zählen nicht."""
    if not os.path.isfile(server_path()):
        return []
    return [k for k, m in MODELS.items()
            if os.path.isfile(model_path(k)) and os.path.getsize(model_path(k)) == m["size"]]


def recommended_model():
    """Das große Modell nur empfehlen, wenn eine NVIDIA-Karte mit genug Speicher gefunden wird."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, **_hidden()).stdout
        if max(int(v) for v in out.split()) >= 10000:
            return "gross"
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return "klein"


def download(url, path, sha256, progress=None, cancel=None):
    """Datei laden (setzt abgebrochene Downloads fort) und Prüfsumme kontrollieren."""
    part = path + ".part"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    digest, have = hashlib.sha256(), 0
    if os.path.exists(part):
        with open(part, "rb") as fh:
            while chunk := fh.read(1 << 20):
                if cancel and cancel.is_set():
                    raise Cancelled
                digest.update(chunk)
                have += len(chunk)
    req = urllib.request.Request(url, headers={"User-Agent": "RibbonDesigner",
                                               **({"Range": f"bytes={have}-"} if have else {})})
    try:
        resp = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as exc:
        if exc.code != 416:
            raise
        resp = None   # Datei war schon vollständig, es fehlte nur noch die Prüfung
    if resp is not None:
        with resp:
            if have and resp.status != 206:   # Server kann nicht fortsetzen
                digest, have = hashlib.sha256(), 0
            total = have + int(resp.headers.get("Content-Length") or 0)
            with open(part, "ab" if have else "wb") as fh:
                while chunk := resp.read(1 << 20):
                    if cancel and cancel.is_set():
                        raise Cancelled
                    fh.write(chunk)
                    digest.update(chunk)
                    have += len(chunk)
                    if progress:
                        progress(have, total)
        if have < total:
            raise KIError("Die Verbindung wurde unterbrochen. Beim nächsten Versuch geht es an dieser Stelle weiter.")
    if digest.hexdigest() != sha256:
        os.remove(part)
        raise KIError("Die geladene Datei ist beschädigt (Prüfsumme falsch). Bitte noch einmal versuchen.")
    os.replace(part, path)


def install(key, progress=None, cancel=None):
    """Laufzeit und Modell laden. progress(Schritt, geladen, gesamt)."""
    m = MODELS[key]
    os.makedirs(data_dir(), exist_ok=True)
    if not os.path.isfile(server_path()):
        if not WIN:
            raise KIError("llama-server wurde nicht gefunden. Bitte llama.cpp installieren.")
        zp = os.path.join(data_dir(), "llama.zip")
        download(RUNTIME["url"], zp, RUNTIME["sha256"], progress and (lambda a, b: progress("llama.cpp", a, b)), cancel)
        target = os.path.dirname(server_path())
        tmp = target + ".neu"
        shutil.rmtree(tmp, ignore_errors=True)
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp)
        # je nach Version liegen die Dateien direkt im Archiv oder in einem Unterordner
        root = next((d for d, _, files in os.walk(tmp) if "llama-server.exe" in files), None)
        if root is None:
            raise KIError("Im Archiv von llama.cpp fehlt llama-server.exe.")
        shutil.rmtree(target, ignore_errors=True)
        os.replace(root, target)
        shutil.rmtree(tmp, ignore_errors=True)
        os.remove(zp)
    if key not in installed_models():
        part = model_path(key) + ".part"
        need = m["size"] - (os.path.getsize(part) if os.path.exists(part) else 0)
        if shutil.disk_usage(data_dir()).free < need + (1 << 30):
            raise KIError("Nicht genug freier Speicherplatz für das KI-Modell.")
        download(_HF.format(**m), model_path(key), m["sha256"],
                 progress and (lambda a, b: progress(m["name"], a, b)), cancel)


def uninstall():
    """Alle KI-Dateien löschen (vorher den Server beenden)."""
    shutil.rmtree(data_dir(), ignore_errors=True)


# ------------------------------------------------------------ Server
def _hidden():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if WIN else {}


def _die_with_parent(proc):
    """Windows beendet den Server mit, falls der Ribbon Designer abstürzt (Job-Objekt).
    Der zurückgegebene Griff muss offen bleiben."""
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("LimitFlags", w.DWORD),
                    ("mn", ctypes.c_size_t), ("mx", ctypes.c_size_t), ("n", w.DWORD),
                    ("aff", ctypes.c_size_t), ("prio", w.DWORD), ("sched", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("mem", ctypes.c_size_t * 4)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    job = k.CreateJobObjectW(None, None)
    info = Extended()
    info.basic.LimitFlags = 0x2000   # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    ok = (job and k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
          and k.AssignProcessToJobObject(job, int(proc._handle)))
    return job if ok else None


class Server:
    """llama-server im Hintergrund – nur von diesem PC erreichbar und mit zufälligem Schlüssel."""

    def __init__(self):
        self.proc = self.key = self.port = self._job = self._conn = None
        self.model = None
        atexit.register(self.stop)

    @property
    def log(self):
        return os.path.join(data_dir(), "server.log")

    def running(self, key):
        return self.proc is not None and self.proc.poll() is None and self.model == key

    def start(self, key, cancel=None):
        if self.running(key):
            return
        self.stop()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.key, self.model = secrets.token_hex(16), key
        cmd = [server_path(), "-m", model_path(key), "--host", "127.0.0.1", "--port", str(self.port),
               "-c", "8192", "--parallel", "1", "--reasoning", "off", "--no-ui",
               "--sleep-idle-seconds", str(IDLE_SECONDS)]
        # Schlüssel über die Umgebung, damit er nicht in der Prozessliste steht
        env = {**os.environ, "LLAMA_API_KEY": self.key}
        os.makedirs(data_dir(), exist_ok=True)
        with open(self.log, "wb") as log:
            if WIN:   # sonst sucht der Server seine DLLs im entpackten Ordner der .exe
                import ctypes
                ctypes.windll.kernel32.SetDllDirectoryW(None)
            try:
                self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env,
                                             cwd=os.path.dirname(server_path()), **_hidden())
            except OSError as exc:
                raise KIError("Die KI konnte nicht starten. Einzelheiten stehen in der Datei server.log im KI-Ordner.") from exc
            finally:
                if WIN and hasattr(sys, "_MEIPASS"):
                    ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
        if WIN:
            self._job = _die_with_parent(self.proc)
        end = time.time() + 300
        while time.time() < end:
            if cancel and cancel.is_set():
                self.stop()
                raise Cancelled
            if self.proc is None or self.proc.poll() is not None:
                self.stop()
                raise KIError("Die KI konnte nicht starten. Einzelheiten stehen in der Datei server.log im KI-Ordner.")
            try:
                c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
                c.request("GET", "/health")
                if c.getresponse().status == 200:
                    return
            except OSError:
                pass
            time.sleep(0.3)
        self.stop()
        raise KIError("Die KI antwortet nicht.")

    def stop(self):
        proc, self.proc, self.model = self.proc, None, None
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(10)
        if self._job:
            import ctypes
            from ctypes import wintypes
            ctypes.windll.kernel32.CloseHandle(wintypes.HANDLE(self._job))
            self._job = None

    def abort(self):
        """Laufende Anfrage abbrechen – der Server hört auf zu rechnen, sobald die Verbindung weg ist."""
        conn = self._conn
        if conn is not None and conn.sock is not None:
            try:
                conn.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def chat(self, messages, schema, temperature, cancel=None):
        body = {"messages": messages, "temperature": temperature, "max_tokens": 1000, "stream": True,
                "cache_prompt": True, "seed": secrets.randbelow(2 ** 31),
                "response_format": {"type": "json_schema", "json_schema": {"name": "entwurf", "schema": schema}}}
        self._conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=900)
        text = ""
        try:
            self._conn.connect()
            if cancel and cancel.is_set():
                raise Cancelled
            self._conn.request("POST", "/v1/chat/completions", json.dumps(body).encode(),
                               {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
            resp = self._conn.getresponse()
            if resp.status != 200:
                raise KIError("Die KI hat einen Fehler gemeldet: " + resp.read(500).decode("utf-8", "replace"))
            for line in resp:
                if line.startswith(b"data: ") and line.strip() != b"data: [DONE]":
                    for ch in json.loads(line[6:]).get("choices") or []:
                        text += (ch.get("delta") or {}).get("content") or ""
        except (OSError, http.client.HTTPException) as exc:
            if cancel and cancel.is_set():
                raise Cancelled from exc
            raise KIError("Die Verbindung zur KI ist abgebrochen.") from exc
        finally:
            self._conn.close()
            self._conn = None
        if cancel and cancel.is_set():
            raise Cancelled
        try:
            return json.loads(text)
        except ValueError as exc:
            raise KIError("Die Antwort der KI war unvollständig. Bitte noch einmal versuchen.") from exc


# ------------------------------------------------------------ Entwurf: Format und Prüfung
_SYMBOLS = [s for s in B.SYMBOLS if s != "Eigenes Bild"]
_ENUMS = {
    "bg_effect": B.BG_EFFECTS, "wreath_style": B.WREATH_STYLES, "wreath_metal": list(B.METALS),
    "star_layout": B.STAR_LAYOUTS, "star_metal": list(B.METALS), "symbol": _SYMBOLS,
    "symbol_arrangement": B.SYMBOL_ARRANGEMENTS, "symbol2": B.SYMBOL2, "symbol_tint": B.TINTS,
    "text_pos": B.TEXT_POS, "text_plate": B.TEXT_PLATES, "device": R.DEVICE_TYPES, "metal": [m for m in R.METALS if m in B.METALS],
    "frame": R.FRAME_TYPES,
}
_INTS = {"stars": (0, 12), "edge_width": (0, 12), "count": (1, 4)}
_BOOLS = {"bg_vertical", "bg_mirror", "edge_black", "edge_gold", "gold_bars", "wreath", "mirror"}
_COLORS = {"edge_color", "text_color"}
_STRIPES = {"bg_stripes", "stripes"}
_ELEMENTS = ["wreath", "wreath_style", "wreath_metal", "stars", "star_layout", "star_metal", "symbol",
             "symbol_arrangement", "symbol2", "symbol_tint", "text", "text_color", "text_pos", "text_plate"]
FIELDS = {
    "abzeichen": ["bg_stripes", "bg_vertical", "bg_mirror", "bg_effect", "edge_color", "edge_width", "edge_black",
                  "edge_gold", "gold_bars", *_ELEMENTS, "texture"],
    "streifen": ["stripes", "mirror", "frame", "device", "count", "metal", *_ELEMENTS, "texture"],
}
_GEOMETRY = {"wreath_size": 1.0, "wreath_x": 0, "wreath_y": 0, "wreath_rot": 0, "star_size": 1.0, "star_x": 0,
             "star_y": 0, "star_rot": 0, "symbol_size": 1.0, "symbol_x": 0, "symbol_y": 0, "symbol_rot": 0,
             "text_size": 1.0, "text_x": 0, "text_y": 0, "text_rot": 0}
# Ändert sich davon etwas, muss die Lage der Elemente neu berechnet werden
_STRUCTURE = ["wreath", "wreath_style", "stars", "star_layout", "symbol", "symbol_arrangement", "symbol2", "text",
              "text_pos", "text_plate"]
MAX_STRIPES = 12
_HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")


def _enum(key, kind):
    if key == "texture":
        return B.TEXTURES if kind == "abzeichen" else R.TEXTURES
    return _ENUMS.get(key)


def templates(kind):
    return B.presets() if kind == "abzeichen" else R.PRESETS


def default_item(kind):
    base = B.default_badge("")
    if kind == "abzeichen":
        return base
    extra = {k: v for k, v in base.items() if k in _ELEMENTS or k in _GEOMETRY
             or k in ("extra_symbols", "star_avoid", "symbol_file", "symbol_flip_h", "symbol_flip_v")}
    return {**extra, **R.default_ribbon(""), "type": "streifen"}


def _max_stripes(key, base):
    """Beim Ändern dürfen keine Streifen des Originals verloren gehen."""
    return max(MAX_STRIPES, len((base or {}).get(key) or []))


def schema(kind, base=None):
    """JSON-Schema: Das Modell kann nur Werte liefern, die es im Programm wirklich gibt."""
    hexcol = {"type": "string", "pattern": "^#[0-9a-f]{6}$"}
    props = {"idee": {"type": "string", "maxLength": 220},
             "nicht_moeglich": {"type": "string", "maxLength": 160},
             "vorlage": {"type": "string", "enum": ["Keine", *templates(kind)]},
             "name": {"type": "string", "minLength": 1, "maxLength": 40}}
    for key in FIELDS[kind]:
        values = _enum(key, kind)
        if key in _STRIPES:
            props[key] = {"type": "array", "minItems": 1, "maxItems": _max_stripes(key, base), "items": {
                "type": "object", "properties": {"color": hexcol, "width": {"type": "integer", "minimum": 1, "maximum": 100}},
                "required": ["color", "width"], "additionalProperties": False}}
        elif values:
            values = list(values)
            if base and base.get(key) == "Eigenes Bild":   # eigenes Bild beim Ändern behalten dürfen
                values.append("Eigenes Bild")
            props[key] = {"type": "string", "enum": values}
        elif key in _INTS:
            lo, hi = _INTS[key]
            props[key] = {"type": "integer", "minimum": lo, "maximum": hi}
        elif key in _BOOLS:
            props[key] = {"type": "boolean"}
        elif key in _COLORS:
            props[key] = hexcol
        else:
            props[key] = {"type": "string", "maxLength": 20}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def clean(raw, kind, base=None):
    """Nur gültige Werte übernehmen – Projektdatei und Zeichenprogramm bekommen nie etwas Unerwartetes."""
    out = {}
    for key in FIELDS[kind]:
        if key not in raw:
            continue
        v, values = raw[key], _enum(key, kind)
        if key in _STRIPES:
            st = [{"color": s["color"].lower(), "width": max(1, min(100, int(s["width"])))}
                  for s in (v if isinstance(v, list) else [])
                  if isinstance(s, dict) and _HEX.match(str(s.get("color"))) and isinstance(s.get("width"), (int, float))]
            if st:
                out[key] = st[:_max_stripes(key, base)]
        elif values:
            if v in values or (base and v == "Eigenes Bild" == base.get(key)):
                out[key] = v
        elif key in _INTS:
            if isinstance(v, (int, float)):
                out[key] = max(_INTS[key][0], min(_INTS[key][1], int(v)))
        elif key in _BOOLS:
            out[key] = bool(v)
        elif key in _COLORS:
            if _HEX.match(str(v)):
                out[key] = v.lower()
        else:
            out[key] = " ".join(str(v).split())[:20]
    return out


def _render(item, only):
    hits = {}
    fn = B.render_ribbon_full if item.get("type") == "streifen" else B.render_badge
    fn(item, 1, hits=hits, only=only)
    return hits


def _fit(item, key, prefix, box_w, box_h, cy, largest=1.6):
    """Element so groß wie möglich in den Kasten setzen, Mitte auf Höhe cy (Grund-Einheiten)."""
    lo = 0.3
    item[prefix + "_size"] = 0.5   # klein messen, damit nichts am Bildrand abgeschnitten wird
    x0, y0, x1, y1 = _render(item, {key}).get(key) or (0, 0, 1, 1)
    f = 0.5 * min(box_w / max(x1 - x0, 1), box_h / max(y1 - y0, 1))
    item[prefix + "_size"] = round(max(lo, min(largest, f)), 2)
    _, y0, _, y1 = _render(item, {key}).get(key) or (0, cy, 0, cy)
    item[prefix + "_y"] = round(item[prefix + "_y"] + cy - (y0 + y1) / 2)


def layout(item):
    """Größe und Lage von Kranz, Sternen, Symbol und Text so wählen, dass nichts übereinander liegt."""
    item.update(_GEOMETRY)
    H = B.RIBBON_H if item.get("type") == "streifen" else B.BASE_H
    s = H / B.BASE_H
    wreath, sym, text = item.get("wreath"), item.get("symbol", "Keins") != "Keins", item.get("text", "")
    n = int(item.get("stars", 0))
    rund = "Rund" in item.get("wreath_style", "")

    # Text: über Kranz oder Symbol wäre er nicht lesbar
    sides = item.get("text_pos") == "Links und rechts" and 0 < len(text) <= 4 and not wreath
    if text and not sides:
        if wreath or sym or n:
            item["text_pos"] = "Unten"
        elif item.get("text_pos") == "Links und rechts":
            item["text_pos"] = "Mitte"
        if wreath and item["text_pos"] == "Unten" and item.get("text_plate") == "Keine":
            item["text_plate"] = "Schriftband Silber" if item.get("wreath_metal") in ("Silber", "Weiß") else "Schriftband Gold"
    bottom = bool(text) and item["text_pos"] == "Unten"

    # Sterne – die gewünschte Anzahl bleibt immer erhalten, nur die Anordnung passt sich an
    row = ""   # Reihe neben einem Symbol: "oben" oder "unten"
    if n:
        lay = item.get("star_layout", "Reihe")
        if sym:
            if wreath and n <= 3 and not bottom:
                lay = "Unter dem Kranz"
            elif n % 2 or sides:
                lay, row = "Reihe", "oben" if bottom or wreath else "unten"
                if wreath and rund:   # der runde Kranz lässt oben keinen Platz für die Reihe
                    item["wreath_style"], rund = item["wreath_style"].replace("Rund", "Schwingen"), False
            else:
                lay = "Links und rechts"
        elif wreath and n > 3 and n % 2 == 0:
            lay = "Links und rechts"
        elif (lay == "Unter dem Kranz" and (not wreath or bottom or n > 3)
              or lay == "Kreis (Europa)" and (n < 5 or bottom or wreath)
              or lay == "1 oben, 2 unten" and n not in (3, 6)
              or lay == "Links und rechts" and (n % 2 or sides)):
            lay = "Reihe"
        if lay == "Links und rechts":
            size = {1: 0.9, 2: 0.7, 3: 0.6, 4: 0.5}.get(n // 2, 0.42) * s
            item["star_y"] = -10 if bottom else 0
        elif row:
            size = min(0.5 if wreath else 0.6, (130 if wreath else 330) / (n * 46)) * s
            item["star_y"] = round((0.12 if row == "oben" else 0.87) * H - H / 2)
        elif lay == "Kreis (Europa)":
            size = 0.62 * s
        elif lay == "Unter dem Kranz":
            size = 0.7
        else:
            rows = {3: 2, 6: 3}[n] if lay == "1 oben, 2 unten" else 1
            wide = (150 if wreath else 150 if sides else 340) / (n * 46 if rows == 1 else 46 * rows)
            size = min(1.1, wide, (1.7 if rows == 1 else 2.4 / rows) * s * (0.6 if bottom else 0.75))
            item["star_y"] = (-26 if bottom else -14) if wreath else (-18 if bottom else 0)
        item["star_layout"], item["star_size"] = lay, max(0.3, size)
    under = wreath and n and item["star_layout"] == "Unter dem Kranz"
    beside = n and item["star_layout"] == "Links und rechts"
    if wreath:
        item["wreath_size"] = (0.86 if beside or rund or bottom else 1.0) * s
        item["wreath_y"] = -8 if bottom else 0

    # Symbol
    if sym:
        if under:
            box = (100, 58, 44)
        elif row and wreath:
            box = (84, 48, 62)
        elif wreath and bottom:
            box = (96, 64, 62) if rund else (130, 64, 50)
        elif wreath:
            box = (100, 68, 72) if rund else (140, 80, 60)
        elif row and bottom:
            box = (200, 66, 70)
        elif row:
            box = (130 if sides else 250, 90, 60)
        elif bottom:
            box = (220, 86, 54)
        else:
            box = (130 if sides else 170 if beside else 250, 116, 76)
        _fit(item, "symbol", "symbol", box[0], box[1] * s, box[2] * s)

    # Text
    if text:
        pos = item["text_pos"]
        if pos == "Links und rechts":
            item["text_pos"] = "Mitte"   # nur eine der beiden Seiten messen
            _fit(item, "text", "text", 76, 60 * s, H / 2, 1.5)
            item["text_pos"] = pos
        elif pos == "Mitte":
            _fit(item, "text", "text", 330, 70 * s, H / 2, 2.0)
        else:
            _fit(item, "text", "text", 300, 32 * s, (0.86 if pos == "Unten" else 0.16) * H, 1.1)
    for key in _GEOMETRY:
        if key.endswith("_size"):
            item[key] = round(float(item[key]), 2)
    return item


def _lum(rgb):
    lin = [(c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in rgb[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _readable_text(item):
    """Schriftfarbe austauschen, wenn sie sich vom Grund kaum abhebt."""
    if not item.get("text") or item.get("text_plate", "Keine") != "Keine":
        return
    fn = B.render_ribbon_full if item.get("type") == "streifen" else B.render_badge
    base = {**item, "text": "", "stars": 0, "symbol": "Keins", "wreath": False, "extra_symbols": []}
    img = fn(base, 1).convert("RGB")
    hits = _render(item, {"text"}).get("text") or (0, 0, *img.size)
    grounds = [_lum(p) for _, p in img.crop(tuple(int(v) for v in hits)).resize((24, 6)).getcolors(144)]

    def contrast(col):
        t = _lum(B._hex(col))
        return min((max(t, g) + 0.05) / (min(t, g) + 0.05) for g in grounds)

    if contrast(item["text_color"]) < 2.5:
        item["text_color"] = max((item["text_color"], "#d4af37", "#f4f4f4", "#161616"), key=contrast)


def _visible_cross(item, kind):
    """Das rote Kreuz hat keinen Metallrand: Auf rotem oder dunklem Grund den mittleren Streifen weiß färben."""
    if item.get("symbol") != "Rotes Kreuz":
        return
    key, mirror = ("bg_stripes", "bg_mirror") if kind == "abzeichen" else ("stripes", "mirror")
    st = item[key] = copy.deepcopy(item[key])
    mid = st[-1]
    if not item.get(mirror):
        half, pos = sum(x["width"] for x in st) / 2, 0
        for mid in st:
            pos += mid["width"]
            if pos >= half:
                break
    if _lum(B._hex(mid["color"])) < 0.45:
        mid["color"] = "#f4f4f4"


def _merge_devices(item):
    """Auflagen sitzen fest in der Bandmitte. Kommen weitere Elemente dazu, werden sie zu Kranz und Sternen."""
    device = item.get("device", "Keine")
    if device == "Keine" or not (item["wreath"] or item["stars"] or item["text"] or item["symbol"] != "Keins"):
        return
    if "Eichenlaub" in device and not item["wreath"]:
        item["wreath"], item["wreath_metal"] = True, item["metal"]
    if "Stern" in device and not item["stars"]:
        item["stars"], item["star_metal"] = int(item.get("count", 1)), item["metal"]
    item["device"] = "Keine"


def build(raw, kind, base=None):
    """Antwort des Modells → fertiger Eintrag. base: Eintrag, der geändert werden soll."""
    values = clean(raw, kind, base)
    item = {**default_item(kind), **copy.deepcopy(base or {}), **values}
    if kind == "abzeichen" and not base:
        item["bg_vignette"] = 0.5 if "Strahlen" in item["bg_effect"] else 0.3
    item["name"] = " ".join(str(raw.get("name") or "").split())[:40] or (base or {}).get("name") or "KI-Entwurf"
    _visible_cross(item, kind)
    if not base:
        _merge_devices(item)
    source = base or templates(kind).get(raw.get("vorlage"))
    if source is not None:
        source = {**default_item(kind), **source}
    if source is not None and all(source.get(k) == item.get(k) for k in _STRUCTURE):
        item.update({k: source[k] for k in _GEOMETRY if k in source})   # gleicher Aufbau: Lage übernehmen
    else:
        layout(item)
    _readable_text(item)
    return item


# ------------------------------------------------------------ Anweisung an das Modell
def compact(item, kind, full=False):
    """Eintrag im Format der KI; Standardwerte weglassen, damit die Anweisung kurz bleibt."""
    d = default_item(kind)
    return {k: item[k] for k in FIELDS[kind] if k in item and (full or item[k] != d.get(k))}


# Fertige Entwürfe der EUDEF (Bilder im Ordner „vorlagen“), so weit wie möglich im Format des Programms
_EUDEF = {
    "Ausbilder grün": dict(bg_stripes=[{"color": "#235c35", "width": 1}], edge_color="#f4f4f4", edge_black=False),
    "Drei Sterne": dict(bg_stripes=[{"color": "#0b0b33", "width": 1}], edge_color="#0b0b33", stars=3, star_metal="Weiß"),
    "Ende Dienstbereich": dict(bg_stripes=[{"color": "#0f1a3a", "width": 1}], bg_effect="Strahlen", edge_gold=True,
                               gold_bars=True, wreath=True, stars=6, star_layout="Links und rechts", star_metal="Weiß"),
    "Leiste einen Beitrag": dict(bg_stripes=[{"color": "#5a1020", "width": 1}], bg_effect="Strahlen",
                                 edge_color="#f4f4f4", edge_gold=True, gold_bars=True, wreath=True,
                                 symbol="Stern (groß)", stars=6, star_layout="Links und rechts", star_metal="Weiß"),
    "Spende": dict(bg_stripes=[{"color": "#0f3d2a", "width": 1}], bg_effect="Strahlen", edge_gold=True, gold_bars=True),
    "Sniper 1000 Meter": dict(bg_stripes=[{"color": "#1c1f17", "width": 1}], bg_effect="Strahlen", edge_color="#c95a5a",
                              edge_gold=True, gold_bars=True, symbol="Fadenkreuz", symbol_tint="Gold", text="1000 M",
                              text_pos="Unten"),
    "Führung von oben (Drohne)": dict(bg_stripes=[{"color": "#1c3654", "width": 1}], edge_color="#a8a8a8",
                                      symbol="Drohne", symbol_tint="Silber"),
    "One Man Army": dict(bg_stripes=[{"color": "#4a5a34", "width": 1}], bg_effect="Verlauf", edge_color="#1f2123",
                         edge_black=False, edge_gold=True, wreath=True, symbol="Schütze (Gewehr)"),
    "Teamkill Totenkopf": dict(bg_stripes=[{"color": "#4f2475", "width": 1}], edge_color="#f4f4f4", edge_black=False,
                               symbol="Totenkopf", symbol_tint="Weiß", text="TK", text_pos="Links und rechts"),
}
# Fast gleiche Vorlagen nur einmal zeigen
_SKIP = {"Stunden 200", "Stunden 300", "Stunden 400", "Kampfsanitäter 1 Stern", "Ausbilder Stufe 2",
         "Ausbilder Stufe 3", "Ausbilder Stufe 4", "Totenkopf mit Gewehren"}

_RULES = """Du bist Gestalter für Ordensbänder (Ribbons) eines Arma-3-Clans. Aus der Beschreibung des Benutzers machst du \
genau einen Entwurf als JSON. Das Programm zeichnet ihn und kümmert sich selbst um Größe und Lage aller Elemente.

Stil: prunkvoll und militärisch, angelehnt an US-Militär und Bundeswehr. Satte, eher dunkle Stofffarben, dazu wenige \
Akzente in Gold, Silber oder Weiß. Höchstens drei bis vier Farben. Metall muss sich vom Grund abheben: kein Gold auf \
Gelb oder Orange, kein Silber auf Weiß oder Grau. Das rote Kreuz braucht in der Mitte einen weißen Grund.

Regeln:
- Ausdrückliche Wünsche (Farben, Anzahl der Sterne, Symbol, Text) immer genau umsetzen. Sie gehen vor Stil und Vorlage. \
Nennt der Benutzer Farben, bestimmen sie Grund und Rand; andere Farben der Vorlage fallen weg.
- Nur hinzufügen, was zum Thema passt. Text nur, wenn der Benutzer einen Text wünscht oder eine Zahl gezeigt werden soll, sonst "".
- Gibt es ein gewünschtes Motiv nicht als Symbol, nimm das nächstliegende oder "Keins" und schreibe in \
"nicht_moeglich" kurz, was fehlt. Sonst bleibt "nicht_moeglich" leer.
- "idee": ein kurzer Satz, was der Entwurf ausdrückt und warum er so aussieht.
- "vorlage": Name der Vorlage, an die du dich anlehnst, sonst "Keine".
- "name": kurzer Name der Auszeichnung.

Felder:
- wreath/wreath_style/wreath_metal: Kranz. Er wirkt feierlich und passt zu hohen Auszeichnungen.
- stars: Anzahl der Sterne, 0 = keine. star_layout: "Kreis (Europa)" nur ab 5 Sternen, "Unter dem Kranz" nur mit Kranz und bis 3 Sterne.
- symbol: Hauptmotiv. symbol_arrangement "Gekreuzt" passt zu Gewehren und Messern. symbol2 nur für ein Paar aus zwei Motiven.
- symbol_tint: Metall des Symbols ("Original" beim roten Kreuz).
- text_pos "Links und rechts" nur bis 4 Zeichen. text_plate: Plakette hinter dem Text.
"""
_RULES_KIND = {
    "abzeichen": """- bg_stripes: Streifen des Grundes mit color und width (Verhältnis der Breiten). Ein Streifen = einfarbig. \
bg_vertical true = senkrechte Streifen, false = waagerechte. bg_mirror true = Streifen spiegeln; der letzte ist dann die Mitte.
- bg_effect "Strahlen" wirkt besonders prunkvoll. edge_color/edge_width: Rand links und rechts in Prozent, 0 = kein Rand.
- edge_black/edge_gold: feine Linien neben dem Rand. gold_bars: Goldleisten oben und unten.
""",
    "streifen": """- stripes: senkrechte Streifen mit color und width (Verhältnis der Breiten). mirror true = spiegeln; \
der letzte Streifen ist dann die Mitte. Fast immer true. Klassische Ordensbänder haben 3 bis 7 klare Streifen.
- device/count/metal: kleine Auflagen auf dem Band. Entweder Auflagen oder Kranz/Sterne/Symbol verwenden, nicht beides.
- frame: Metallrahmen um das Band.
""",
}


def system_prompt(kind):
    items = [(n, it) for n, it in templates(kind).items() if n not in _SKIP]
    lines = [f"{n}: {json.dumps(compact(it, kind), ensure_ascii=False, separators=(',', ':'))}" for n, it in items]
    if kind == "abzeichen":
        lines += [f"{n}: {json.dumps(d, ensure_ascii=False, separators=(',', ':'))}" for n, d in _EUDEF.items()]
    std = json.dumps(compact(default_item(kind), kind, True), ensure_ascii=False, separators=(",", ":"))
    return (_RULES + _RULES_KIND[kind] + "\nStandardwerte: " + std
            + "\n\nVorlagen des Clans (nur Abweichungen von den Standardwerten):\n" + "\n".join(lines))


STYLES = ["Gemischt", "Nah an den Vorlagen", "Frei und kreativ"]
_STYLE_TEXT = {
    "nah": ("Halte dich eng an die am besten passende Vorlage: Aufbau, Farben und Rand übernehmen, nur ändern, was die "
            "Beschreibung verlangt.", 0.5),
    "mittel": ("Nimm Farbwelt und Stil der Vorlagen als Ausgangspunkt, wandle Aufbau und Einzelheiten aber eigenständig ab.",
               0.8),
    "frei": ("Sei kreativ: Entwirf etwas Eigenes, das in keiner Vorlage so vorkommt, mit eigener Farbidee und eigenem Aufbau. "
             "Der Stil bleibt militärisch und prunkvoll. \"vorlage\" ist \"Keine\".", 1.0),
}


def style_for(style, i):
    """Bei „Gemischt“ wird jeder weitere Vorschlag freier: nah an der Vorlage, abgewandelt, eigene Idee."""
    if style == "Nah an den Vorlagen":
        return "nah"
    if style == "Frei und kreativ":
        return "frei"
    return ("nah", "mittel", "frei")[i % 3]


def propose(server, wish, kind, style="Gemischt", i=0, previous=(), base=None, lang="de", cancel=None):
    """Einen Vorschlag holen: (Eintrag, Idee, was nicht ging). previous: bisherige Vorschläge derselben Runde."""
    parts = ["Beschreibung des Benutzers:\n" + wish.strip()[:1500]]
    if base:
        parts.append("Ändere diesen vorhandenen Entwurf. Alles, was die Beschreibung nicht anspricht, bleibt genau gleich:\n"
                     + json.dumps({"name": base.get("name", ""), **compact(base, kind, True)}, ensure_ascii=False))
        temp = 0.3 + 0.3 * i
    else:
        text, temp = _STYLE_TEXT[style_for(style, i)]
        parts.append(text)
    if previous:
        parts.append("Diese Vorschläge gibt es schon. Mach einen deutlich anderen (ausdrückliche Wünsche gelten weiter):\n"
                     + "\n".join(json.dumps(compact(p, kind), ensure_ascii=False) for p in previous))
    if lang == "en":
        parts.append('Schreibe "idee", "nicht_moeglich" und "name" auf Englisch.')
    raw = server.chat([{"role": "system", "content": system_prompt(kind)},
                       {"role": "user", "content": "\n\n".join(parts)}], schema(kind, base), temp, cancel)
    return build(raw, kind, base), str(raw.get("idee", "")), str(raw.get("nicht_moeglich", ""))
