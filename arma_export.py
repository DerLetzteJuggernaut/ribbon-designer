"""Export der Ribbons für Arma 3 (.paa) und Arma Reforger / Arma 4 (Enfusion-Workbench).

Arma 3
  * Texturen müssen Zweierpotenzen sein (z. B. 256×256, 512×256).
  * Das Spiel liest .paa – dieses Modul schreibt sie selbst (DXT5 mit Alphakanal, alle Mipmaps),
    damit keine weiteren Programme nötig sind. Sind die offiziellen Arma 3 Tools installiert,
    kann stattdessen ImageToPAA.exe benutzt werden.
  * Dazu entstehen config.cpp (Mod), description.ext (Mission) und auf Wunsch squad.xml.

Arma Reforger / Arma 4 (Enfusion)
  * Die Workbench importiert .png/.tif selbst zu .edds. Wir liefern Zweierpotenz-Größen mit Alphakanal.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys

from PIL import Image, ImageFilter

# --------------------------------------------------------------------------- Größen
ARMA3_TARGETS = {
    "Abzeichen / Insignia 256×256": (256, 256, "insignia"),
    "Abzeichen / Insignia 128×128": (128, 128, "insignia"),
    "Squad-Logo (squad.xml) 256×256": (256, 256, "squad"),
    "Textur 512×256": (512, 256, "texture"),
    "Textur 1024×512": (1024, 512, "texture"),
}
ENFUSION_TARGETS = {
    "Textur 512×256": (512, 256),
    "Textur 1024×512": (1024, 512),
    "Textur 2048×1024": (2048, 1024),
    "Quadratisch 512×512": (512, 512),
}


def is_pow2(n):
    return n > 0 and n & (n - 1) == 0


def fit(img, w, h, margin=0.04):
    """Bild unverzerrt mittig in eine transparente w×h-Fläche einpassen."""
    img = img.convert("RGBA")
    f = min(w * (1 - 2 * margin) / img.width, h * (1 - 2 * margin) / img.height)
    nw, nh = max(1, round(img.width * f)), max(1, round(img.height * f))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(img.resize((nw, nh), Image.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
    return bleed(out)


def bleed(img):
    """Farbe in die durchsichtigen Pixel hinein ausdehnen – verhindert dunkle Ränder,
    wenn das Spiel die Textur verkleinert (Mipmaps)."""
    a = img.getchannel("A")
    if a.getextrema()[0] == 255:
        return img
    filled = img
    for r in (2, 6, 18):
        blur = filled.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA")
        blur.putalpha(255)
        base = blur.copy()
        base.paste(filled, (0, 0), filled.getchannel("A").point(lambda v: 255 if v > 0 else 0))
        filled = base
    out = filled.copy()
    out.putalpha(a)
    return out


def safe_class(name):
    s = "".join(c if c.isalnum() else "_" for c in name.replace("ä", "ae").replace("ö", "oe")
                .replace("ü", "ue").replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue").replace("ß", "ss"))
    s = "_".join(p for p in s.split("_") if p) or "Ribbon"
    return ("R_" + s) if s[0].isdigit() else s


# --------------------------------------------------------------------------- DXT5
def _c565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _rgb(c):
    r, g, b = (c >> 11) & 31, (c >> 5) & 63, c & 31
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


def _alpha_block(al):
    a0, a1 = max(al), min(al)
    bits = 0
    if a0 != a1:
        span = a0 - a1
        for i, a in enumerate(al):
            s = (a0 - a) * 7 * 2 + span
            s //= 2 * span  # gerundet 0..7
            idx = 0 if s == 0 else 1 if s == 7 else s + 1
            bits |= idx << (3 * i)
    return bytes((a0, a1)) + bits.to_bytes(6, "little")


def _color_block(px):
    """px: 16 × (r, g, b, a). Gibt 8 Bytes (zwei 565-Farben + Indizes) zurück."""
    pts = [p[:3] for p in px if p[3] > 0] or [p[:3] for p in px]
    n = len(pts)
    mr = sum(p[0] for p in pts) / n
    mg = sum(p[1] for p in pts) / n
    mb = sum(p[2] for p in pts) / n
    # Hauptachse der Farben (Kovarianz, Potenz-Iteration)
    crr = cgg = cbb = crg = crb = cgb = 0.0
    for r, g, b in pts:
        dr, dg, db = r - mr, g - mg, b - mb
        crr += dr * dr; cgg += dg * dg; cbb += db * db
        crg += dr * dg; crb += dr * db; cgb += dg * db
    ax = (1.0, 1.0, 1.0)
    for _ in range(4):
        ax = (crr * ax[0] + crg * ax[1] + crb * ax[2],
              crg * ax[0] + cgg * ax[1] + cgb * ax[2],
              crb * ax[0] + cgb * ax[1] + cbb * ax[2])
        m = max(abs(ax[0]), abs(ax[1]), abs(ax[2]))
        if m < 1e-9:
            ax = (1.0, 1.0, 1.0)
            break
        ax = (ax[0] / m, ax[1] / m, ax[2] / m)
    proj = [(p[0] - mr) * ax[0] + (p[1] - mg) * ax[1] + (p[2] - mb) * ax[2] for p in pts]
    lo, hi = min(proj), max(proj)
    pmax = pts[proj.index(hi)]
    pmin = pts[proj.index(lo)]
    c0, c1 = _c565(*pmax), _c565(*pmin)
    if c0 < c1:
        c0, c1 = c1, c0
    if c0 == c1:
        return struct.pack("<HHI", c0, c1, 0)
    e0, e1 = _rgb(c0), _rgb(c1)
    d = (e1[0] - e0[0], e1[1] - e0[1], e1[2] - e0[2])
    dd = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
    bits = 0
    for i, (r, g, b, _a) in enumerate(px):
        t = ((r - e0[0]) * d[0] + (g - e0[1]) * d[1] + (b - e0[2]) * d[2]) / dd
        s = min(3, max(0, int(t * 3 + 0.5)))
        bits |= (0, 2, 3, 1)[s] << (2 * i)
    return struct.pack("<HHI", c0, c1, bits)


def dxt5(img):
    """RGBA-Bild (Seiten Vielfache von 4) → DXT5-Daten."""
    w, h = img.size
    data = img.tobytes()
    out = bytearray()
    row = w * 4
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            px = []
            for y in range(by, by + 4):
                o = y * row + bx * 4
                seg = data[o:o + 16]
                px.extend((seg[i], seg[i + 1], seg[i + 2], seg[i + 3]) for i in (0, 4, 8, 12))
            out += _alpha_block([p[3] for p in px])
            out += _color_block(px)
    return bytes(out)


def _tagg(name, payload):
    return b"GGAT" + name[::-1].encode("ascii") + struct.pack("<I", len(payload)) + payload


def write_paa(img, path):
    """Bild als Arma-PAA (DXT5, mit allen Mipmaps bis 4×4) speichern."""
    img = img.convert("RGBA")
    w, h = img.size
    if not (is_pow2(w) and is_pow2(h)) or min(w, h) < 4:
        raise ValueError(f"Arma braucht Zweierpotenzen (z. B. 256×256), nicht {w}×{h}")
    levels = []
    cur = img
    while True:
        levels.append(cur)
        if min(cur.size) <= 4 or len(levels) == 16:
            break
        cur = cur.resize((cur.width // 2, cur.height // 2), Image.LANCZOS)
    blocks = [dxt5(lv) for lv in levels]
    # Durchschnittsfarbe (wird von Arma für weit entfernte Darstellung genutzt), als BGRA
    small = img.resize((1, 1), Image.BOX).getpixel((0, 0))
    avg = bytes((small[2], small[1], small[0], small[3]))
    head = struct.pack("<H", 0xFF05)
    taggs = _tagg("AVGC", avg) + _tagg("MAXC", b"\xff\xff\xff\xff") + _tagg("FLAG", struct.pack("<I", 1))
    offs_len = len(_tagg("OFFS", bytes(64)))
    pos = len(head) + len(taggs) + offs_len + 2  # + Palette (ushort 0)
    offsets = []
    for lv, data in zip(levels, blocks):
        offsets.append(pos)
        pos += 4 + 3 + len(data)
    offs = struct.pack("<16I", *(offsets + [0] * (16 - len(offsets))))
    with open(path, "wb") as fh:
        fh.write(head + taggs + _tagg("OFFS", offs) + struct.pack("<H", 0))
        for lv, data in zip(levels, blocks):
            fh.write(struct.pack("<HH", lv.width, lv.height))
            fh.write(len(data).to_bytes(3, "little"))
            fh.write(data)
        fh.write(bytes(6))  # leere Mipmap (0×0) + Abschluss


def read_paa(path):
    """Kleiner Leser für die eigenen PAA-Dateien (Kontrolle/Tests). Gibt das größte Bild zurück."""
    with open(path, "rb") as fh:
        b = fh.read()
    typ = struct.unpack_from("<H", b, 0)[0]
    if typ != 0xFF05:
        raise ValueError("nur DXT5")
    p = 2
    while b[p:p + 4] == b"GGAT":
        ln = struct.unpack_from("<I", b, p + 8)[0]
        p += 12 + ln
    p += 2 + 3 * struct.unpack_from("<H", b, p)[0]
    w, h = struct.unpack_from("<HH", b, p)
    size = int.from_bytes(b[p + 4:p + 7], "little")
    data = b[p + 7:p + 7 + size]
    img = Image.new("RGBA", (w, h))
    px = img.load()
    i = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            a0, a1 = data[i], data[i + 1]
            abits = int.from_bytes(data[i + 2:i + 8], "little")
            if a0 > a1:
                pal_a = [a0, a1] + [((7 - j) * a0 + j * a1) // 7 for j in range(1, 7)]
            else:
                pal_a = [a0, a1] + [((5 - j) * a0 + j * a1) // 5 for j in range(1, 5)] + [0, 255]
            c0, c1, cbits = struct.unpack_from("<HHI", data, i + 8)
            e0, e1 = _rgb(c0), _rgb(c1)
            pal_c = [e0, e1, tuple((2 * x + y) // 3 for x, y in zip(e0, e1)),
                     tuple((x + 2 * y) // 3 for x, y in zip(e0, e1))]
            for k in range(16):
                c = pal_c[(cbits >> (2 * k)) & 3]
                px[bx + k % 4, by + k // 4] = (*c, pal_a[(abits >> (3 * k)) & 7])
            i += 16
    return img


# --------------------------------------------------------------------------- Arma 3 Tools
def find_imagetopaa():
    """ImageToPAA.exe aus den (kostenlosen) Arma 3 Tools suchen – nur unter Windows."""
    if not sys.platform.startswith("win"):
        return None
    cands = []
    try:
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for key in (r"Software\Bohemia Interactive\arma 3 tools",
                        r"Software\WOW6432Node\Bohemia Interactive\arma 3 tools"):
                try:
                    with winreg.OpenKey(root, key) as k:
                        cands.append(os.path.join(winreg.QueryValueEx(k, "path")[0], "ImageToPAA", "ImageToPAA.exe"))
                except OSError:
                    pass
    except ImportError:
        pass
    for base in (os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 os.environ.get("ProgramFiles", r"C:\Program Files")):
        cands.append(os.path.join(base, "Steam", "steamapps", "common", "Arma 3 Tools", "ImageToPAA",
                                  "ImageToPAA.exe"))
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def _to_paa(img, png_path, paa_path, tool=None):
    if tool:
        try:
            subprocess.run([tool, png_path, paa_path], check=True, timeout=120,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if os.path.isfile(paa_path):
                return "ImageToPAA"
        except (OSError, subprocess.SubprocessError):
            pass
    write_paa(img, paa_path)
    return "intern"


# --------------------------------------------------------------------------- Export
def export_arma3(entries, folder, target, prefix="EUDEF", author="", tool=None, save_png=None):
    """entries: [(Name, Bild)], target: Schlüssel aus ARMA3_TARGETS.
    Legt im Ordner <prefix>_ribbons/ die Texturen und Konfigurationsdateien an. Gibt den Ordner zurück."""
    w, h, kind = ARMA3_TARGETS[target]
    save_png = save_png or (lambda im, p: im.save(p))
    pre = safe_class(prefix or "EUDEF")
    addon = f"{pre.lower()}_ribbons"
    root = os.path.join(folder, addon)
    data = os.path.join(root, "data")
    os.makedirs(data, exist_ok=True)
    done, used = [], set()
    for name, img in entries:
        cls = f"{pre}_{safe_class(name)}"
        base, n = cls, 2
        while cls.lower() in used:
            cls = f"{base}_{n}"
            n += 1
        used.add(cls.lower())
        fname = cls.lower() + "_ca"
        tex = fit(img, w, h)
        png = os.path.join(data, fname + ".png")
        save_png(tex, png)
        how = _to_paa(tex, png, os.path.join(data, fname + ".paa"), tool)
        done.append((cls, name, fname, how))
    auth = (author or prefix or "").replace('"', "'")

    def esc(s):
        return s.replace('"', "'")

    # Frühere Exporte in denselben Ordner behalten: Liste aller Abzeichen fortschreiben
    index_path = os.path.join(root, "ribbons_index.json")
    try:
        with open(index_path, encoding="utf-8") as fh:
            index = {k: v for k, v in json.load(fh).items()
                     if os.path.isfile(os.path.join(data, v[1] + ".paa"))}
    except (OSError, ValueError, AttributeError):
        index = {}
    for cls, name, fname, _ in done:
        index[cls] = [name, fname]
    with open(index_path, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)
    listed = [(cls, n, f, "") for cls, (n, f) in sorted(index.items())]

    with open(os.path.join(root, "config.cpp"), "w", encoding="utf-8") as fh:
        fh.write(f"// Erstellt mit Ribbon Designer (© 2026 sir_calcifer, Discord)\n// Ordner \"{addon}\" mit dem Addon Builder (Arma 3 Tools) "
                 f"zu {addon}.pbo packen.\n\n")
        fh.write(f"class CfgPatches\n{{\n    class {pre}_Ribbons\n    {{\n        name = \"{esc(pre)} Ribbons\";\n"
                 f"        author = \"{auth}\";\n        units[] = {{}};\n        weapons[] = {{}};\n"
                 f"        requiredVersion = 1.0;\n        requiredAddons[] = {{\"A3_Data_F\"}};\n    }};\n}};\n\n")
        fh.write("class CfgUnitInsignia\n{\n")
        for cls, name, fname, _ in listed:
            fh.write(f"    class {cls}\n    {{\n        displayName = \"{esc(name)}\";\n        author = \"{auth}\";\n"
                     f"        texture = \"\\{addon}\\data\\{fname}.paa\";\n        textureVehicle = \"\";\n    }};\n")
        fh.write("};\n")
    with open(os.path.join(root, "description.ext"), "w", encoding="utf-8") as fh:
        fh.write("// In die description.ext der Mission einfügen und den Ordner \"data\" in den Missionsordner\n"
                 "// kopieren. Zuweisen z. B. mit:  [player, \"" + (done[0][0] if done else "") +
                 "\"] call BIS_fnc_setUnitInsignia;\n\nclass CfgUnitInsignia\n{\n")
        for cls, name, fname, _ in listed:
            fh.write(f"    class {cls}\n    {{\n        displayName = \"{esc(name)}\";\n        author = \"{auth}\";\n"
                     f"        texture = \"data\\{fname}.paa\";\n        textureVehicle = \"\";\n    }};\n")
        fh.write("};\n")
    if kind == "squad" and done:
        cls, name, fname, _ = done[0]
        shutil.copyfile(os.path.join(data, fname + ".paa"), os.path.join(root, "logo.paa"))
        with open(os.path.join(root, "squad.xml"), "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0"?>\n<!DOCTYPE squad SYSTEM "squad.dtd">\n'
                     f'<squad nick="{esc(pre)}">\n    <name>{esc(prefix or pre)}</name>\n'
                     '    <email></email>\n    <web></web>\n    <picture>logo.paa</picture>\n'
                     '    <title>' + esc(prefix or pre) + '</title>\n</squad>\n')
    return root, done


def export_enfusion(entries, folder, target, prefix="EUDEF", save_png=None):
    """Arma Reforger / Arma 4: PNG und TIF in Zweierpotenz-Größe für den Import in die Workbench."""
    w, h = ENFUSION_TARGETS[target]
    save_png = save_png or (lambda im, p: im.save(p))
    pre = safe_class(prefix or "EUDEF")
    root = os.path.join(folder, f"{pre}_Ribbons_Enfusion")
    os.makedirs(root, exist_ok=True)
    done, used = [], set()
    for name, img in entries:
        base = f"{pre}_{safe_class(name)}"
        fname, n = base, 2
        while fname.lower() in used:
            fname = f"{base}_{n}"
            n += 1
        used.add(fname.lower())
        tex = fit(img, w, h)
        save_png(tex, os.path.join(root, fname + ".png"))
        tex.save(os.path.join(root, fname + ".tif"), compression="tiff_lzw")
        done.append(fname)
    return root, done


README_ARMA3 = {
    "de": """Ribbon Designer – Export für Arma 3
=====================================

Inhalt
  data\\*_ca.paa     Texturen für das Spiel (DXT5 mit Transparenz, Zweierpotenz-Größe)
  data\\*_ca.png     dieselben Bilder als PNG (zum Ansehen oder für ImageToPAA/TexView)
  config.cpp        Mod-Konfiguration: alle Ribbons als Abzeichen (CfgUnitInsignia)
  description.ext   dasselbe für eine einzelne Mission
  squad.xml/logo.paa  nur beim Export als Squad-Logo

A) Als Mod (für den ganzen Server)
  1. Arma 3 Tools (kostenlos auf Steam) installieren, „Addon Builder“ starten.
  2. Diesen Ordner ({addon}) als Quelle wählen und zu {addon}.pbo packen.
  3. Die PBO in einen Mod-Ordner legen, z. B. @{prefix}_Ribbons\\addons\\{addon}.pbo, und laden.
  4. Die Abzeichen erscheinen im Arsenal unter „Abzeichen“ (Insignia).

B) Nur in einer Mission
  1. Den Ordner „data“ in den Missionsordner kopieren.
  2. Inhalt von description.ext in die description.ext der Mission übernehmen.
  3. Zuweisen:  [player, "KLASSENNAME"] call BIS_fnc_setUnitInsignia;

C) Squad-Logo (squad.xml)
  squad.xml und logo.paa gemeinsam auf einen Webserver legen und die Adresse der squad.xml
  im Arma-3-Profil eintragen.

Hinweis: Abzeichen sind im Spiel quadratisch. Ribbons werden deshalb unverzerrt mittig
eingepasst, der Rest bleibt durchsichtig.
""",
    "en": """Ribbon Designer – export for Arma 3
=====================================

Contents
  data\\*_ca.paa     in-game textures (DXT5 with transparency, power-of-two size)
  data\\*_ca.png     the same images as PNG (for viewing or for ImageToPAA/TexView)
  config.cpp        mod config: every ribbon as a unit insignia (CfgUnitInsignia)
  description.ext   the same for a single mission
  squad.xml/logo.paa  only when exporting a squad logo

A) As a mod (whole server)
  1. Install Arma 3 Tools (free on Steam) and start "Addon Builder".
  2. Pick this folder ({addon}) as source and pack it to {addon}.pbo.
  3. Put the PBO in a mod folder, e.g. @{prefix}_Ribbons\\addons\\{addon}.pbo, and load the mod.
  4. The insignia show up in the Arsenal under "Insignia".

B) In a single mission
  1. Copy the "data" folder into the mission folder.
  2. Paste the content of description.ext into the mission's description.ext.
  3. Assign:  [player, "CLASSNAME"] call BIS_fnc_setUnitInsignia;

C) Squad logo (squad.xml)
  Upload squad.xml and logo.paa together to a web server and enter the squad.xml URL
  in your Arma 3 profile.

Note: insignia are square in game. Ribbons are fitted in the middle without distortion,
the rest stays transparent.
""",
}

README_ENFUSION = {
    "de": """Ribbon Designer – Export für Arma Reforger / Arma 4 (Enfusion)
===============================================================

Die Enfusion-Engine (Arma Reforger, Arma 4) wandelt Bilder in der Workbench selbst
in ihr Format (.edds) um. Hier liegen die Ribbons in Zweierpotenz-Größe mit Transparenz,
als .tif (von der Workbench bevorzugt) und als .png.

So geht's
  1. Arma Reforger Tools (Steam) starten und dein Mod-Projekt öffnen.
  2. Die Dateien in einen Ordner deines Projekts kopieren, z. B. UI\\Textures\\Ribbons.
  3. Im Resource Browser Rechtsklick auf die Datei → „Register and Import“.
     Die Workbench legt daneben die .edds an.
  4. Die .edds z. B. in einem ImageWidget, Layout oder Material verwenden.

Arma 4 nutzt ebenfalls Enfusion; der Weg wird dort voraussichtlich gleich sein.
""",
    "en": """Ribbon Designer – export for Arma Reforger / Arma 4 (Enfusion)
===============================================================

The Enfusion engine (Arma Reforger, Arma 4) converts images to its own format (.edds)
inside the Workbench. This folder holds the ribbons at power-of-two size with transparency,
as .tif (preferred by the Workbench) and as .png.

How to
  1. Start Arma Reforger Tools (Steam) and open your mod project.
  2. Copy the files into a folder of your project, e.g. UI\\Textures\\Ribbons.
  3. In the Resource Browser right-click the file → "Register and Import".
     The Workbench creates the .edds next to it.
  4. Use the .edds e.g. in an ImageWidget, layout or material.

Arma 4 also runs on Enfusion; the workflow is expected to be the same there.
""",
}
