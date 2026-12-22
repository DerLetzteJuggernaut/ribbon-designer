"""Papiere für die Urkunde. Alle Texturen werden berechnet, es sind keine Bilddateien nötig.

Die Zufallswerte sind fest: Vorschau, PNG und PDF zeigen immer dasselbe Blatt.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat

PAPERS = {   # Name: (Papier, Schrift, feine Schrift, dunkel?)
    "Elfenbein": ((250, 243, 224), (44, 36, 26), (112, 92, 58), False),
    "Weiß": ((255, 255, 255), (30, 30, 34), (104, 92, 66), False),
    "Pergament": ((232, 208, 158), (48, 32, 16), (96, 66, 30), False),
    "Büttenpapier": ((244, 238, 224), (40, 34, 28), (104, 86, 56), False),
    "Leinen": ((242, 235, 218), (40, 34, 26), (104, 84, 52), False),
    "Marmor": ((240, 238, 234), (34, 34, 40), (98, 84, 56), False),
    "Kraftpapier": ((205, 172, 126), (40, 26, 14), (76, 50, 24), False),
    "Tarnmuster (dezent)": ((222, 214, 186), (36, 38, 24), (84, 76, 42), False),
    "Dunkel": ((20, 25, 38), (238, 230, 208), (206, 176, 104), True),
    "Marmor schwarz": ((20, 20, 24), (240, 234, 216), (214, 184, 112), True),
    "Leder dunkelbraun": ((58, 34, 22), (244, 232, 206), (222, 190, 124), True),
    "Samt dunkelblau": ((16, 30, 66), (240, 234, 216), (216, 186, 114), True),
}
RES = 6   # Pixel je Millimeter, mit denen die Textur berechnet wird


def _noise(rng, w, h, cell, smooth=Image.BICUBIC):
    """Weiches Rauschen; cell = Größe der Flecken in Pixeln (Zahl oder (waagerecht, senkrecht))."""
    cx, cy = cell if isinstance(cell, tuple) else (cell, cell)
    # etwas größer rechnen und zuschneiden, damit keine Kanten entstehen
    gw, gh = math.ceil(w / cx) + 3, math.ceil(h / cy) + 3
    img = Image.frombytes("L", (gw, gh), rng.randbytes(gw * gh))
    return img.resize((round(gw * cx), round(gh * cy)), smooth).crop((round(cx), round(cy), round(cx) + w, round(cy) + h))


def _clouds(rng, w, h, cell, octaves=4):
    """Wolken aus mehreren, immer feineren Lagen Rauschen."""
    out = _noise(rng, w, h, cell)
    for i in range(1, octaves):
        out = Image.blend(out, _noise(rng, w, h, max(cell / 2 ** i, 1)), 0.4 * 0.6 ** (i - 1))
    return ImageOps.autocontrast(out, cutoff=1)


def _emboss(height, dist=1):
    """Höhenbild von links oben beleuchten; 128 = eben."""
    return ImageChops.subtract(height, ImageChops.offset(height, dist, dist), scale=1, offset=128)


def _light(img, relief, amount):
    """Relief als Licht und Schatten auf das Bild legen."""
    img.paste((255, 255, 255), (0, 0), relief.point(lambda v: int(min(255, max(0, v - 128) * 2 * amount))))
    img.paste((0, 0, 0), (0, 0), relief.point(lambda v: int(min(255, max(0, 128 - v) * 2 * amount))))


def _edge(img, color, amount, start=110):
    """Zum Rand hin nachdunkeln."""
    ring = Image.radial_gradient("L").resize(img.size)
    img.paste(color, (0, 0), ring.point(lambda v: int(min(255, max(0, v - start) * amount))))


def _veins(rng, w, h, count, width):
    """Marmoradern: Linien, die schräg über das Blatt wandern, dünner werden und sich verzweigen."""
    m = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(m)

    def grow(x, y, angle, thick, level, depth):
        drift = angle
        while thick > 0.5 and -60 < x < 2 * w + 60 and -60 < y < 2 * h + 60:
            step = rng.uniform(8, 26)
            angle += rng.gauss(0, 0.34) + (drift - angle) * 0.25
            nx, ny = x + math.cos(angle) * step, y + math.sin(angle) * step
            d.line([(x, y), (nx, ny)], fill=max(20, min(255, int(level * rng.uniform(0.6, 1.1)))),
                   width=max(1, round(thick * rng.uniform(0.5, 1.3))))
            x, y, thick = nx, ny, thick * rng.uniform(0.975, 1.01)
            if depth < 3 and rng.random() < 0.045:
                grow(x, y, angle + rng.choice((-1, 1)) * rng.uniform(0.35, 1.0), thick * 0.6, level * 0.7, depth + 1)
    lean = rng.uniform(0.75, 1.0)
    for i in range(count):   # gleichmäßig entlang der oberen und linken Kante verteilt
        t = (i + rng.uniform(0.2, 0.8)) / count * (w + h) * 2
        x, y = (t - 2 * h, -20) if t > 2 * h else (-20, 2 * h - t)
        grow(x, y, lean + rng.gauss(0, 0.16), width * rng.uniform(0.6, 1.4), 255 * rng.uniform(0.5, 1), 0)
    m = m.resize((w, h), Image.LANCZOS)
    halo = m.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.9))   # weicher Schimmer um die Ader
    return ImageChops.lighter(m, halo)


def _fibres(rng, w, h, count, length, dark, light):
    """Einzelne Papierfasern: (dunkle Maske, helle Maske)."""
    out = []
    for n, strength in ((count, dark), (count, light)):
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        for _ in range(n):
            x, y, a = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, math.pi * 2)
            bend, pts = rng.uniform(-0.5, 0.5), []
            for _ in range(6):
                pts.append((x, y))
                x, y, a = x + math.cos(a) * length / 6, y + math.sin(a) * length / 6, a + bend
            d.line(pts, fill=rng.randint(strength // 3, strength), width=1)
        out.append(m.filter(ImageFilter.GaussianBlur(0.6)))
    return out


# ------------------------------------------------------------ einzelne Papiere
def _plain(img, rng, base):
    dark = tuple(int(c * 0.72) for c in base)
    img.paste(dark, (0, 0), _clouds(rng, *img.size, 130, 2).point(lambda v: max(0, v - 150) // 3))
    _edge(img, dark, 0.55, 120)


def _parchment(img, rng, base):
    w, h = img.size
    img.paste((196, 154, 92), (0, 0), _clouds(rng, w, h, 420, 5).point(lambda v: int(max(0, v - 100) * 0.62)))
    img.paste((248, 232, 194), (0, 0), _clouds(rng, w, h, 360, 4).point(lambda v: int(max(0, v - 120) * 0.7)))
    _light(img, _emboss(_clouds(rng, w, h, 22, 4), 2), 0.07)
    dark, light = _fibres(rng, w, h, 700, 30, 90, 120)
    img.paste((130, 88, 42), (0, 0), dark)
    img.paste((255, 244, 214), (0, 0), light)
    d = Image.new("L", (w, h), 0)   # einzelne Stockflecken
    draw = ImageDraw.Draw(d)
    for _ in range(90):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1, 5)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=rng.randint(25, 80))
    img.paste((120, 76, 32), (0, 0), d.filter(ImageFilter.GaussianBlur(1.5)))
    # unregelmäßig nachgedunkelter Rand
    ring = ImageChops.add(Image.radial_gradient("L").resize((w, h)), _clouds(rng, w, h, 200, 4).point(
        lambda v: 96 + v // 4), 1, -128)
    img.paste((112, 68, 28), (0, 0), ring.point(lambda v: int(min(170, max(0, v - 118) * 1.1))))


def _laid(img, rng, base):
    """Büttenpapier: körnige Oberfläche, Fasern und eine leichte Wolkigkeit."""
    w, h = img.size
    _light(img, _emboss(_noise(rng, w, h, 5).filter(ImageFilter.GaussianBlur(1)), 2), 0.24)
    _light(img, _emboss(_noise(rng, w, h, 2)), 0.05)
    img.paste((196, 176, 138), (0, 0), _clouds(rng, w, h, 150, 3).point(lambda v: int(max(0, v - 130) * 0.4)))
    dark, light = _fibres(rng, w, h, 1100, 34, 120, 200)
    img.paste((120, 92, 56), (0, 0), dark)
    img.paste((255, 255, 255), (0, 0), light)
    _edge(img, (170, 146, 104), 0.5, 140)


def _linen(img, rng, base):
    w, h = img.size
    across = _noise(rng, w, h, (46, 3), Image.BILINEAR)   # Schussfäden
    along = _noise(rng, w, h, (3, 46), Image.BILINEAR)    # Kettfäden
    weave = ImageChops.add(across, along, 2)
    _light(img, _emboss(weave, 1), 0.36)
    img.paste((178, 154, 112), (0, 0), weave.point(lambda v: int(max(0, 132 - v) * 0.9)))
    _edge(img, (160, 134, 92), 0.55, 135)


def _marble(img, rng, base):
    w, h = img.size
    img.paste((198, 198, 202), (0, 0), _clouds(rng, w, h, 300, 5).point(lambda v: int(max(0, v - 90) * 0.8)))
    img.paste((132, 134, 142), (0, 0), _veins(rng, w, h, 9, 5).point(lambda v: int(v * 0.62)))
    img.paste((150, 150, 158), (0, 0), _veins(rng, w, h, 14, 2.4).point(lambda v: int(v * 0.4)))
    img.paste((196, 164, 104), (0, 0), _veins(rng, w, h, 5, 3).point(lambda v: int(v * 0.6)))


def _kraft(img, rng, base):
    w, h = img.size
    img.paste((168, 130, 84), (0, 0), _clouds(rng, w, h, 60, 4).point(lambda v: int(max(0, v - 110) * 0.45)))
    _light(img, _emboss(_noise(rng, w, h, (9, 2)), 1), 0.07)
    dark, light = _fibres(rng, w, h, 4200, 22, 150, 130)
    img.paste((92, 58, 26), (0, 0), dark)
    img.paste((240, 214, 170), (0, 0), light)
    _edge(img, (104, 68, 32), 0.7, 130)


def _camo(img, rng, base):
    w, h = img.size
    for color, limit in (((190, 184, 142), 132), ((168, 170, 128), 168), ((196, 172, 132), 176)):
        patch = _clouds(rng, w, h, 120, 3).point(lambda v, limit=limit: 255 if v > limit else 0)
        img.paste(color, (0, 0), patch.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: int(v * 0.62)))
    _light(img, _emboss(_noise(rng, w, h, 3)), 0.06)
    _edge(img, (110, 104, 66), 0.6, 135)


def _black_marble(img, rng, base):
    w, h = img.size
    img.paste((52, 54, 64), (0, 0), _clouds(rng, w, h, 280, 5).point(lambda v: int(max(0, v - 110) * 0.95)))
    img.paste((150, 152, 164), (0, 0), _veins(rng, w, h, 10, 2.4).point(lambda v: int(v * 0.3)))
    img.paste((206, 164, 84), (0, 0), _veins(rng, w, h, 9, 4.5).point(lambda v: int(v * 0.72)))


def _leather(img, rng, base):
    """Narben: Abstand zum nächsten Punkt eines unregelmäßigen Rasters ergibt kleine Felder mit Furchen."""
    w, h = img.size
    a, b = _noise(rng, w, h, 9), _noise(rng, w, h, 9)
    pores = ImageChops.darker(ImageChops.difference(a, b), Image.new("L", (w, h), 60)).point(lambda v: v * 4)
    pores = pores.filter(ImageFilter.GaussianBlur(1.2))
    img.paste((108, 66, 42), (0, 0), _clouds(rng, w, h, 260, 4).point(lambda v: int(max(0, v - 100) * 0.7)))
    _light(img, _emboss(pores, 2), 0.16)
    img.paste((22, 11, 6), (0, 0), pores.point(lambda v: int(max(0, 90 - v) * 1.3)))
    _edge(img, (18, 9, 4), 1.2, 110)


def _velvet(img, rng, base):
    w, h = img.size
    img.paste((52, 84, 160), (0, 0), _clouds(rng, w, h, 240, 3).point(lambda v: int(max(0, v - 120) * 0.75)))
    _light(img, _emboss(_noise(rng, w, h, (2, 4))), 0.07)
    _edge(img, (3, 6, 18), 1.2, 100)


_MAKE = {"Pergament": _parchment, "Büttenpapier": _laid, "Leinen": _linen, "Marmor": _marble, "Kraftpapier": _kraft,
         "Tarnmuster (dezent)": _camo, "Marmor schwarz": _black_marble, "Leder dunkelbraun": _leather,
         "Samt dunkelblau": _velvet, "Elfenbein": _plain, "Dunkel": _plain}


@lru_cache(maxsize=4)
def _sheet(name, w, h):
    base = PAPERS[name][0]
    img = Image.new("RGB", (w * RES, h * RES), base)
    if name in _MAKE:
        _MAKE[name](img, random.Random(name), base)
    return img


def sheet(name, w, h, size, strength=1.0):
    """Blatt von w × h Millimetern in size Pixeln. strength: 0 = glatt, 1 = volle Textur."""
    img = _sheet(name, w, h)
    if strength < 1:
        img = Image.blend(Image.new("RGB", img.size, PAPERS[name][0]), img, max(0.0, strength))
    return img.resize(size, Image.LANCZOS)


@lru_cache(maxsize=4)
def _relief(name, w, h):
    """Nur die Struktur eines Papiers, ohne seine Farbe: 128 = unverändert, auf allen Papieren ähnlich kräftig."""
    gray = _sheet(name, w, h).convert("L")
    # große Helligkeitsunterschiede (dunkler Rand) herausrechnen, dafür reicht ein kleines Bild
    soft = gray.resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(6)).resize(gray.size, Image.BICUBIC)
    out = ImageChops.subtract(gray, soft, 1, 128)
    gain = min(9.0, 30 / max(ImageStat.Stat(out).stddev[0], 0.01))
    return out.point(lambda v: int(max(0, min(255, 128 + (v - 128) * gain))))


def imprint(img, mask, name, w, h, strength=1.0):
    """Struktur des Papiers auf bereits Gezeichnetes übertragen (dort, wo mask hell ist)."""
    if name == "Weiß" or strength <= 0:
        return
    relief = _relief(name, w, h).resize(img.size, Image.BILINEAR)
    for color, side, gain, top in (((255, 246, 214), 1, 1.0, 105), ((28, 16, 4), -1, 1.9, 190)):
        shade = relief.point(lambda v, side=side, gain=gain, top=top: int(
            min(top, max(0, (v - 128) * side) * gain) * strength))
        img.paste(color, (0, 0), ImageChops.multiply(shade, mask))
