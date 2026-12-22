"""Zeichnet Verleihungsurkunden in A4 (hoch oder quer) und speichert sie als PDF.

Kommt ohne Fenster aus, die Oberfläche steht in urkunde_dialog.py. Alle Maße in Millimetern, s = Pixel je Millimeter.
"""
from __future__ import annotations

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import badge_render as B
import fonts
import papier

FORMATS = {"A4 hoch": (210, 297), "A4 quer": (297, 210)}
GOLD = (190, 146, 44)


def defaults():
    """Neue Urkunde. Texte in der Sprache der Oberfläche setzt das Fenster ein."""
    return {"format": "A4 hoch", "paper": "Elfenbein", "texture": 1.0, "gold_texture": 0.0, "color": "#14284b", "logo": "", "clan": "", "title": "",
            "rank": "", "name": "", "text": "", "date": "", "date_label": "", "signature": "", "role": "", "signed": True, "seal": True,
            "font_title": "Cinzel", "font_name": "Cinzel", "font_text": "EB Garamond", "font_signature": "Great Vibes"}


def fill(text, data, ribbon_name):
    for key, value in (("{name}", data.get("name", "")), ("{dienstgrad}", data.get("rank", "")),
                       ("{rank}", data.get("rank", "")), ("{ribbon}", ribbon_name)):
        text = text.replace(key, value)
    return text


# ------------------------------------------------------------ Rahmen und Siegel
def _corner(s):
    """Eichenlaub mit Eicheln für die linke obere Ecke (durchsichtiger Grund)."""
    q = 2 * s
    size = int(62 * q)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    k = 0.32 * q
    o = 15.5 * q
    d = ImageDraw.Draw(img)
    # zwei Zweige: einer nach rechts, einer nach unten
    for horizontal in (True, False):
        def pt(a, b, horizontal=horizontal):
            return (o + a * q, o + b * q) if horizontal else (o + b * q, o + a * q)
        d.line([pt(t, 0.8 * math.sin(t / 5)) for t in range(0, 37)], fill=B.METALS["Gold"][3] + (255,),
               width=max(int(0.7 * q), 1), joint="curve")
        for i in range(6, -1, -1):
            t, length = 4 + i * 5.2, (12.5 - i * 0.85) * q
            for side in (-1, 1):
                x, y = pt(t, 0.8 * math.sin(t / 5))
                ang = side * 40 if horizontal else 90 - side * 40
                B._draw_leaf(img, x, y, length, length * 0.5, ang, "Gold", k)
        x, y = pt(37, 0)
        B._draw_leaf(img, x, y, 8 * q, 4 * q, 0 if horizontal else 90, "Gold", k)
    B._draw_leaf(img, o + 2 * q, o + 2 * q, 17 * q, 8.5 * q, 45, "Gold", k)
    B._draw_star(img, o, o, 6.6 * q, "Gold", k)
    return img.resize((size // 2, size // 2), Image.LANCZOS)


def _frame(img, w, h, s, color):
    d = ImageDraw.Draw(img)

    def ring(inset, width, fill):
        d.rectangle([round(inset * s), round(inset * s), round((w - inset) * s) - 1, round((h - inset) * s) - 1],
                    outline=fill, width=max(1, round(width * s)))
    ring(8, 1.1, GOLD)
    ring(9.1, 5.2, color)
    ring(14.3, 1.1, GOLD)
    ring(17, 0.3, GOLD)
    corner = _corner(s)
    cw = corner.width
    for flip_x in (False, True):
        for flip_y in (False, True):
            c = corner
            if flip_x:
                c = c.transpose(Image.FLIP_LEFT_RIGHT)
            if flip_y:
                c = c.transpose(Image.FLIP_TOP_BOTTOM)
            img.paste(c, (img.width - cw if flip_x else 0, img.height - cw if flip_y else 0), c)


def _seal(s, text, color):
    """Goldenes Siegel mit Stern, umlaufendem Text und zwei Bändern. Gibt ein Bild von 46 × 56 mm zurück."""
    q = 2 * s
    img = Image.new("RGBA", (int(46 * q), int(56 * q)), (0, 0, 0, 0))
    cx, cy, k = 23 * q, 21 * q, 0.3 * q
    d = ImageDraw.Draw(img)
    dark = tuple(int(c * 0.7) for c in color)
    for sx in (-1, 1):   # Bänder
        pts = [(cx + sx * 1.5 * q, cy + 8 * q), (cx + sx * 11 * q, cy + 8 * q), (cx + sx * 15 * q, cy + 32 * q),
               (cx + sx * 10 * q, cy + 28.5 * q), (cx + sx * 6 * q, cy + 33 * q)]
        d.polygon(pts, fill=color + (255,))
        d.line(pts + pts[:1], fill=GOLD + (255,), width=max(int(0.35 * q), 1))
        d.line([(cx + sx * 6 * q, cy + 8 * q), (cx + sx * 10 * q, cy + 28.5 * q)], fill=dark + (255,),
               width=max(int(0.4 * q), 1))
    n = 36
    pts = [(cx + (19 if i % 2 else 17.4) * q * math.cos(math.pi * i / n), cy + (19 if i % 2 else 17.4) * q *
            math.sin(math.pi * i / n)) for i in range(2 * n)]
    B._metal_shape(img, lambda dd, ox, oy: dd.polygon([(x + ox, y + oy) for x, y in pts], fill=255),
                   (cx - 19 * q, cy - 19 * q, cx + 19 * q, cy + 19 * q), "Gold", k)
    edge = B.METALS["Gold"][3]
    for r, wd in ((15.6, 0.35), (15.0, 0.2), (9.7, 0.35)):
        d.ellipse([cx - r * q, cy - r * q, cx + r * q, cy + r * q], outline=edge + (200,), width=max(int(wd * q), 1))
    B._draw_star(img, cx, cy, 8.2 * q, "Gold", k)
    ring = " ".join(text.upper().split())
    if ring:
        ring += " ★ " if len(ring) > 12 else " · "
        size = 4.0 * q
        base = fonts.load("Cinzel", size, ring.replace("★", ""))
        around = 2 * math.pi * 12.3 * q
        ring *= max(1, int(around / (base.getlength(ring.replace("★", "·")) + 1)))
        ring = ring.replace("★", "·")
        wide = base.getlength(ring)
        if wide > around:
            base = fonts.load("Cinzel", size * around / wide, ring)
            wide = base.getlength(ring)
        pos = 0.0
        for ch in ring:   # Buchstaben einzeln rund um den Stern
            cw = base.getlength(ch)
            a = (pos + cw / 2) / wide * 360
            pos += cw
            box = int(7 * q)
            g = Image.new("L", (box, box), 0)
            ImageDraw.Draw(g).text((box / 2, box / 2), ch, font=base, fill=255, anchor="mm")
            g = g.rotate(-a, resample=Image.BICUBIC)
            x = cx + 12.4 * q * math.sin(math.radians(a))
            y = cy - 12.4 * q * math.cos(math.radians(a))
            img.paste(edge + (255,), (int(x - box / 2), int(y - box / 2)), g)
    return img.resize((img.width // 2, img.height // 2), Image.LANCZOS)


# ------------------------------------------------------------ Text
def _wrap(text, font, width):
    lines = []
    for para in text.strip().split("\n"):
        line = ""
        for word in para.split():
            trial = f"{line} {word}".strip()
            if line and font.getlength(trial) > width:
                lines.append(line)
                line = word
            else:
                line = trial
            while font.getlength(line) > width and len(line) > 1:   # überlanges Wort trennen
                cut = len(line) - 1
                while cut > 1 and font.getlength(line[:cut]) > width:
                    cut -= 1
                lines.append(line[:cut])
                line = line[cut:]
        lines.append(line)
    return lines


def _fit_font(name, size, text, width):
    font = fonts.load(name, size, text)
    wide = font.getlength(text)
    return fonts.load(name, size * width / wide, text) if wide > width else font


def _signature_font(name, text, s, width):
    """Handschriften fallen sehr verschieden groß aus: auf die Höhe von Great Vibes bringen."""
    def height(n):
        box = fonts.load(n, 200, text).getbbox("Hg")
        return max(box[3] - box[1], 1)
    return _fit_font(name, min(22, 11 * height("Great Vibes") / height(name)) * s, text, width)


def _spaced(d, cx, y, text, font, fill, gap):
    """Gesperrt gesetzte Zeile, mittig."""
    total = sum(font.getlength(c) + gap for c in text) - gap
    x = cx - total / 2
    for c in text:
        d.text((x, y), c, font=font, fill=fill, anchor="lm")
        x += font.getlength(c) + gap


# ------------------------------------------------------------ Urkunde
def render(data, ribbon, ribbon_name="", s=4.0, logo=None):
    """Urkunde als RGB-Bild. ribbon und logo: RGBA-Bilder. s = Pixel je Millimeter (300 dpi = 11,81)."""
    data = {**defaults(), **data}
    w, h = FORMATS.get(data["format"], FORMATS["A4 hoch"])
    wide = w > h
    W, H = round(w * s), round(h * s)
    paper = data["paper"] if data["paper"] in papier.PAPERS else "Elfenbein"
    _, ink, soft, dark = papier.PAPERS[paper]
    color = B._hex(data["color"])
    head = (222, 182, 84) if dark else color
    if not dark and sum(color) > 480:   # helle Rahmenfarbe wäre als Schrift nicht lesbar
        head = ink
    img = papier.sheet(paper, w, h, (W, H), float(data["texture"]))
    d = ImageDraw.Draw(img)

    def gilded(fn, *args):
        """Goldenes zeichnen – auf Wunsch nimmt es die Struktur des Papiers an, als wäre es darauf geprägt."""
        strength = float(data["gold_texture"])
        before = img.copy() if strength > 0 else None
        fn(*args)
        if before is not None:
            mask = ImageChops.difference(img, before).convert("L").point(lambda v: 255 if v > 6 else 0)
            papier.imprint(img, mask, paper, w, h, strength)

    gilded(_frame, img, w, h, s, color)
    cx = W / 2
    inner = (w - 74 if wide else w - 56) * s

    # Bausteine von oben nach unten: (Höhe in mm, Abstand davor als Gewicht, Zeichenfunktion(y in Pixeln))
    blocks = []

    def add(height, weight, fn):
        blocks.append((height, weight, fn))

    def line(text, font_name, size, fill, weight, width=inner):
        font = _fit_font(font_name, size * s, text, width)
        x0, y0, x1, y1 = font.getbbox(text)

        def put(y):
            d.text((cx - (x0 + x1) / 2, y - y0), text, font=font, fill=fill)
        add((y1 - y0) / s, weight, lambda y: gilded(put, y) if dark and fill == head else put(y))

    if logo is not None:
        lh = 19 if wide else 25
        f = min(lh * s / logo.height, 70 * s / logo.width)
        lg = logo.resize((max(1, round(logo.width * f)), max(1, round(logo.height * f))), Image.LANCZOS)
        add(lg.height / s, 0, lambda y: img.paste(lg, (round(cx - lg.width / 2), round(y)), lg))
    clan = data["clan"].strip()
    if clan:
        size, gap = 5.4, 1.1
        font = fonts.load(data["font_title"], size * s, clan)
        need = font.getlength(clan) + gap * s * len(clan)
        limit = inner - 24 * s
        if need > limit:
            size, gap = size * limit / need, gap * limit / need
            font = fonts.load(data["font_title"], size * s, clan)
        add(size * 0.8, 0.6, lambda y: _spaced(d, cx, y + size * 0.4 * s, clan, font, soft, gap * s))
    if data["title"].strip():
        line(data["title"].strip(), data["font_title"], 13 if wide else 15, head, 0.8)

    def rule(y):
        y += 1.5 * s
        for sx in (-1, 1):
            d.line([(cx + sx * 5 * s, y), (cx + sx * 42 * s, y)], fill=GOLD, width=max(1, round(0.35 * s)))
            r = 0.8 * s
            d.ellipse([cx + sx * 42 * s - r, y - r, cx + sx * 42 * s + r, y + r], fill=GOLD)
        star = Image.new("RGBA", (int(16 * s), int(16 * s)), (0, 0, 0, 0))
        B._draw_star(star, 8 * s, 8 * s, 5 * s, "Gold", 0.3 * s)
        star = star.resize((int(8 * s), int(8 * s)), Image.LANCZOS)
        img.paste(star, (round(cx - 4 * s), round(y - 4 * s)), star)
    add(3, 0.7, lambda y: gilded(rule, y))

    rw, rh = (104, 40) if wide else (124, 52)
    f = min(rw * s / ribbon.width, rh * s / ribbon.height)
    rib = ribbon.resize((max(1, round(ribbon.width * f)), max(1, round(ribbon.height * f))), Image.LANCZOS)

    def put_ribbon(y):
        x, y = round(cx - rib.width / 2), round(y)
        sh = Image.new("L", (W // 4 + 1, int((rib.height + 24 * s) / 4) + 1), 0)   # weicher Schatten
        ImageDraw.Draw(sh).rectangle([(x + 0.8 * s) / 4, 13.5 * s / 4, (x + rib.width + 0.8 * s) / 4,
                                      (13.2 * s + rib.height) / 4], fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(1.4 * s / 4)).resize((sh.width * 4, sh.height * 4), Image.BILINEAR)
        img.paste((0, 0, 0), (0, round(y - 12 * s)), sh)
        img.paste(rib, (x, y), rib)
    add(rib.height / s, 1.2, put_ribbon)

    rank, name = data["rank"].strip(), data["name"].strip()
    if rank:
        line(rank, data["font_text"], 6.2, soft, 1.2)
    if name:
        line(name, data["font_name"], 11 if wide else 12.5, head, 0.5 if rank else 1.2)
    top = 23 if wide else 29
    bottom = h - (59 if wide else 73)   # darunter: Datum, Siegel, Unterschrift
    text = fill(data["text"], data, ribbon_name).strip()
    if text:   # Schrift so groß wie möglich, bis alles auf das Blatt passt
        used = sum(b[0] for b in blocks) + 3 * len(blocks)
        size = 6.4
        while True:
            font = fonts.load(data["font_text"], size * s, text)
            lines = _wrap(text, font, inner - (0 if wide else 6 * s))
            step = size * 1.32
            if used + step * len(lines) <= bottom - top or size <= 2.6:
                break
            size -= 0.2

        def put_text(y):
            for i, t in enumerate(lines):
                d.text((cx, y + (i + 0.5) * step * s), t, font=font, fill=ink, anchor="mm")
        add(step * len(lines), 1.0, put_text)

    # freien Platz nach Gewicht verteilen
    free = max(0.0, bottom - top - sum(b[0] for b in blocks))
    unit = min(free / max(sum(b[1] for b in blocks[1:]), 0.1), 13)
    y = top + max(0.0, free - unit * sum(b[1] for b in blocks[1:])) * 0.4
    for i, (height, weight, fn) in enumerate(blocks):
        if i:
            y += unit * weight
        fn(y * s)
        y += height

    # unten: Datum links, Siegel in der Mitte, Unterschrift rechts
    base_y = (h - (36 if wide else 42)) * s
    off, half = (72, 30) if wide else (52, 25)
    for sx, value, label, script in ((-1, data["date"].strip(), data["date_label"], False),
                                     (1, data["signature"].strip() if data["signed"] else "", "", True)):
        x = cx + sx * off * s
        d.line([(x - half * s, base_y), (x + half * s, base_y)], fill=soft, width=max(1, round(0.3 * s)))
        if value:
            width = (2 * half - 4) * s
            font = _signature_font(data["font_signature"], value, s, width) if script else \
                _fit_font(data["font_text"], 6 * s, value, width)
            d.text((x, base_y - (2.2 if script else 1.8) * s), value, font=font, fill=ink, anchor="ms")
        if script:   # unter der Linie: Funktion. Der Name nur, wenn dort von Hand unterschrieben wird
            label = "\n".join(v for v in ("" if value else data["signature"].strip(), data["role"].strip()) if v)
        for i, t in enumerate(label.split("\n") if label else []):
            d.text((x, base_y + (5 + i * 5) * s), t, font=_fit_font(data["font_text"], 4.2 * s, t, 2 * half * s),
                   fill=soft, anchor="mm")
    if data["seal"]:
        seal = _seal(s, clan, color)
        if wide:
            f = 0.72
            seal = seal.resize((round(seal.width * f), round(seal.height * f)), Image.LANCZOS)
        gilded(img.paste, seal, (round(cx - seal.width / 2), round(base_y - (20 if wide else 30) * s)), seal)
    return img


def save_pdf(img, path, title, credit, dpi=300):
    """Eine Seite A4, auf 300 dpi gerechnet."""
    img.save(path, "PDF", resolution=dpi, quality=92, title=title, creator=credit, producer=credit)
