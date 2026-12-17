"""Zeichnet Bild-Ribbons (Abzeichen) im Stil der Clan-Entwürfe:
Seitenstreifen, Hintergrund mit Mustern, Eichenlaubkranz, Sterne,
Symbole, Text und ein Stoff-Effekt wie bei echten Bändern.

Grundformat 440 × 152 Pixel (wie die Entwürfe), Export bis 3x = 1320 × 456.
"""
from __future__ import annotations

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps

BASE_W, BASE_H = 440, 152
SS = 2  # Supersampling

METALS = {
    "Gold": ((255, 240, 160), (224, 180, 60), (150, 105, 20), (70, 42, 8)),
    "Silber": ((255, 255, 255), (196, 200, 210), (118, 122, 134), (45, 48, 58)),
    "Bronze": ((240, 190, 130), (180, 118, 60), (105, 62, 25), (55, 30, 10)),
    "Weiß": ((255, 255, 255), (245, 245, 245), (205, 205, 210), (60, 60, 70)),
}

BG_EFFECTS = ["Einfarbig", "Strahlen", "Verlauf", "Strahlen + Verlauf"]
STAR_LAYOUTS = ["Reihe", "1 oben, 2 unten", "Links und rechts", "Kreis (Europa)", "Unter dem Kranz"]
SYMBOLS = ["Keins", "Rotes Kreuz", "Stern (groß)", "Eichenlaub-Zweig", "Eigenes Bild"]
TEXT_POS = ["Mitte", "Links und rechts", "Unten", "Oben"]
TINTS = ["Original", "Gold", "Silber", "Weiß", "Dunkel"]


def default_badge(name="Neues Bild-Ribbon"):
    return {
        "type": "abzeichen",
        "name": name,
        # Grund: Streifen über die ganze Fläche (ein Streifen = einfarbig)
        "bg_stripes": [{"color": "#4b5320", "width": 1}],
        "bg_vertical": True,
        "bg_mirror": False,
        "bg_effect": "Einfarbig",
        "bg_vignette": 0.3,
        # Rand
        "edge_color": "#003399",
        "edge_width": 6,          # % der Breite je Seite
        "edge_black": True,
        "edge_gold": False,
        "gold_bars": False,
        # Kranz
        "wreath": False,
        "wreath_metal": "Gold",
        "wreath_size": 1.0,
        "wreath_y": 0,
        # Sterne
        "stars": 0,
        "star_layout": "Reihe",
        "star_metal": "Gold",
        "star_size": 1.0,
        "star_y": 0,
        "star_x": 0,
        "star_avoid": True,
        # Symbol
        "symbol": "Keins",
        "symbol_file": "",
        "symbol_tint": "Original",
        "symbol_size": 1.0,
        "symbol_y": 0,
        "symbol_x": 0,
        # Text
        "text": "",
        "text_color": "#d4af37",
        "text_size": 1.0,
        "text_pos": "Mitte",
        # Stoff
        "fabric": 0.7,
        "texture": "Seide",
    }


# ---------------------------------------------------------------- Helfer
def _hex(c):
    c = (c or "#000000").lstrip("#")
    if len(c) != 6:
        return (0, 0, 0)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


_GRAD_CACHE = {}


def _metal_gradient(metal):
    if metal in _GRAD_CACHE:
        return _GRAD_CACHE[metal]
    light, mid, dark, _ = METALS[metal]
    n = 64
    g = Image.new("RGB", (n, n))
    px = g.load()
    for y in range(n):
        for x in range(n):
            t = (x * 0.55 + y * 0.85) / (n * 1.4)
            if t < 0.3:
                c = _lerp(light, mid, t / 0.3 * 0.5)
            elif t < 0.45:
                c = _lerp(light, mid, 0.5 + (t - 0.3) / 0.15 * 0.3)
            else:
                c = _lerp(mid, dark, (t - 0.45) / 0.55 * 0.85)
            px[x, y] = c
    _GRAD_CACHE[metal] = g
    return g


def _metal_shape(img, draw_fn, bbox, metal, k, details=None, shadow=True):
    """Zeichnet eine Metallform auf einem lokalen Ausschnitt.
    draw_fn(draw, ox, oy) zeichnet die Form (fill=255) in Ausschnitt-Koordinaten."""
    pad = int(6 * k)
    x0, y0 = int(bbox[0]) - pad, int(bbox[1]) - pad
    x1, y1 = int(bbox[2]) + pad, int(bbox[3]) + pad
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    mask = Image.new("L", (w, h), 0)
    draw_fn(ImageDraw.Draw(mask), -x0, -y0)
    ow = max(k * 1.1, 1)
    edge = METALS[metal][3]
    patch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = mask.filter(ImageFilter.GaussianBlur(ow * 1.6))
        sh = ImageChops.offset(sh, int(ow), int(ow * 1.3)).point(lambda v: int(v * 0.55))
        patch.paste((0, 0, 0, 255), (0, 0), sh)
    grown = mask.filter(ImageFilter.GaussianBlur(ow * 0.7)).point(lambda v: 255 if v > 10 else v * 25)
    patch.paste(edge + (255,), (0, 0), grown)
    grad = _metal_gradient(metal).resize((w, h), Image.BILINEAR)
    patch.paste(grad, (0, 0), mask)
    if details:
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        details(ImageDraw.Draw(overlay), -x0, -y0, edge)
        # Details nur innerhalb der Form, sauber überblendet
        oa = ImageChops.multiply(overlay.getchannel("A"), grown)
        overlay.putalpha(oa)
        patch.alpha_composite(overlay)
    img.alpha_composite(patch, (x0, y0)) if x0 >= 0 and y0 >= 0 else _composite_clip(img, patch, x0, y0)


def _composite_clip(img, patch, x0, y0):
    cx, cy = max(0, -x0), max(0, -y0)
    patch = patch.crop((cx, cy, patch.width, patch.height))
    img.alpha_composite(patch, (max(x0, 0), max(y0, 0)))


def _star_pts(cx, cy, r, rot=-90):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = math.radians(rot + i * 36)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _font(size):
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, int(size))
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=int(size))
    except TypeError:
        return ImageFont.load_default()


# ------------------------------------------------------------ Elemente
def _draw_star(img, cx, cy, r, metal, k):
    pts = _star_pts(cx, cy, r)

    def shape(d, ox, oy):
        d.polygon([(x + ox, y + oy) for x, y in pts], fill=255)

    def det(d, ox, oy, edge):
        for i in range(0, 10, 2):
            d.line([(cx + ox, cy + oy), (pts[i][0] + ox, pts[i][1] + oy)],
                   fill=edge + (110,), width=max(int(k * 0.6), 1))
        # Schattenseite jedes Zackens
        for i in range(0, 10, 2):
            a, b = pts[i], pts[(i + 1) % 10]
            d.polygon([(cx + ox, cy + oy), (a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy)],
                      fill=(0, 0, 0, 35))

    _metal_shape(img, shape, (cx - r, cy - r, cx + r, cy + r), metal, k, det)


def _leaf_poly(bx, by, length, width, angle, lobes=4):
    left, right = [], []
    n = 48
    for i in range(n + 1):
        u = i / n
        base = math.sin(math.pi * min(u * 1.05, 1.0)) ** 0.85
        lobe = 0.62 + 0.38 * abs(math.sin(lobes * math.pi * u + 0.4))
        hw = width / 2 * base * lobe
        left.append((u * length, -hw))
        right.append((u * length, hw))
    pts = left + right[::-1]
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    return [(bx + x * ca - y * sa, by + x * sa + y * ca) for x, y in pts]


def _draw_leaf(img, bx, by, length, width, angle, metal, k):
    poly = _leaf_poly(bx, by, length, width, angle)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    a = math.radians(angle)
    tip = (bx + length * 0.9 * math.cos(a), by + length * 0.9 * math.sin(a))

    def shape(d, ox, oy):
        d.polygon([(x + ox, y + oy) for x, y in poly], fill=255)

    def det(d, ox, oy, edge):
        d.line([(bx + ox, by + oy), (tip[0] + ox, tip[1] + oy)], fill=edge + (200,),
               width=max(int(k * 0.8), 1))
        for j in range(1, 4):
            u = j / 4.2
            px, py = bx + length * u * math.cos(a), by + length * u * math.sin(a)
            for s in (-1, 1):
                aa = a + s * math.radians(50)
                d.line([(px + ox, py + oy),
                        (px + width * 0.35 * math.cos(aa) + ox, py + width * 0.35 * math.sin(aa) + oy)],
                       fill=edge + (130,), width=max(int(k * 0.5), 1))

    _metal_shape(img, shape, (min(xs), min(ys), max(xs), max(ys)), metal, k, det, shadow=True)


def _draw_wreath(img, cx, base_y, size, metal, k):
    """Zwei Eichenlaubzweige, unten mit Schleife gebunden, nach außen oben (wie in den Entwürfen)."""
    u = k * size
    leaf_l, leaf_w = 33 * u, 16 * u
    for side in (-1, 1):
        pts = []
        steps = 8
        for i in range(steps + 1):
            t = i / steps
            pts.append((cx + side * (14 + 108 * t ** 0.7) * u, base_y - (86 * t ** 1.35) * u))
        ImageDraw.Draw(img).line(pts, fill=METALS[metal][3] + (255,), width=max(int(3 * u), 1),
                                 joint="curve")
        # Blätter: von der Spitze nach unten zeichnen, damit untere Blätter oben liegen
        for i in range(steps, 0, -1):
            x, y = pts[i]
            px, py = pts[i - 1]
            ang = math.degrees(math.atan2(y - py, x - px))
            sc = 1.0 - 0.2 * (i / steps)
            if i == steps:
                _draw_leaf(img, x, y, leaf_l * 0.95, leaf_w * 0.95, ang, metal, k)
            _draw_leaf(img, (x + px) / 2, (y + py) / 2, leaf_l * sc, leaf_w * sc, ang - side * 42, metal, k)
            _draw_leaf(img, (x + px) / 2, (y + py) / 2, leaf_l * sc, leaf_w * sc, ang + side * 42, metal, k)
    _draw_bow(img, cx, base_y, u, metal, k)


def _draw_bow(img, cx, cy, u, metal, k):
    """Schleife, die die Zweige bindet: Knoten, zwei Schlaufen, zwei Bandenden.
    Eine einzige Metallform, damit alles im gleichen Farbton erscheint."""
    lw, lh = 13 * u, 7 * u      # Schlaufe
    kr = 4.2 * u               # Knoten

    def loops(d, ox, oy, fill=255, shrink=0.0):
        for sx in (-1, 1):
            x0 = cx + ox + sx * kr * 0.6
            x1 = cx + ox + sx * (kr * 0.6 + lw)
            d.ellipse([min(x0, x1) + shrink, cy + oy - lh / 2 - 1.2 * u + shrink,
                       max(x0, x1) - shrink, cy + oy + lh / 2 - 1.2 * u - shrink], fill=fill)

    def tails(d, ox, oy):
        for sx in (-1, 1):
            d.polygon([(cx + ox + sx * kr * 0.3, cy + oy),
                       (cx + ox + sx * kr * 1.6, cy + oy),
                       (cx + ox + sx * 9 * u, cy + oy + 11 * u),
                       (cx + ox + sx * 6 * u, cy + oy + 9 * u),
                       (cx + ox + sx * 4.5 * u, cy + oy + 12 * u)], fill=255)

    def shape(d, ox, oy):
        tails(d, ox, oy)
        loops(d, ox, oy)
        d.ellipse([cx + ox - kr, cy + oy - kr, cx + ox + kr, cy + oy + kr], fill=255)

    def det(d, ox, oy, edge):
        # Öffnungen der Schlaufen und Kontur des Knotens
        for sx in (-1, 1):
            x0 = cx + ox + sx * (kr * 0.6 + lw * 0.25)
            x1 = cx + ox + sx * (kr * 0.6 + lw * 0.8)
            d.ellipse([min(x0, x1), cy + oy - lh * 0.22 - 1.2 * u, max(x0, x1), cy + oy + lh * 0.22 - 1.2 * u],
                      outline=edge + (200,), width=max(int(k * 0.7), 1))
        d.ellipse([cx + ox - kr, cy + oy - kr, cx + ox + kr, cy + oy + kr], outline=edge + (220,),
                  width=max(int(k * 0.8), 1))

    _metal_shape(img, shape, (cx - kr - lw - 2 * u, cy - lh - 2 * u, cx + kr + lw + 2 * u, cy + 13 * u),
                 metal, k, det)


def _draw_oak_cluster(img, cx, cy, size, metal, k):
    L, W = 52 * k * size, 26 * k * size
    for ang, ln in ((-140, 0.8), (-90, 1.0), (-40, 0.8)):
        _draw_leaf(img, cx, cy + 22 * k * size, L * ln, W * ln, ang, metal, k)
    for s in (-1, 1):
        r = 9 * k * size
        ax, ay = cx + s * 12 * k * size, cy + 22 * k * size

        def shape(d, ox, oy, ax=ax, ay=ay, r=r):
            d.ellipse([ax - r + ox, ay - r * 1.2 + oy, ax + r + ox, ay + r * 1.2 + oy], fill=255)

        _metal_shape(img, shape, (ax - r, ay - r * 1.2, ax + r, ay + r * 1.2), metal, k)


def _draw_cross(img, cx, cy, size, k):
    a = 22 * k * size
    t = a * 0.34
    d = ImageDraw.Draw(img)
    for dx, dy, fill in ((k * 0.8, k * 1.0, (0, 0, 0, 90)), (0, 0, (206, 20, 30, 255))):
        d.rectangle([cx - t + dx, cy - a + dy, cx + t + dx, cy + a + dy], fill=fill)
        d.rectangle([cx - a + dx, cy - t + dy, cx + a + dx, cy + t + dy], fill=fill)


def _tint(im, tint):
    if tint == "Original":
        return im
    alpha = im.getchannel("A")
    gray = ImageOps.grayscale(im)
    if tint in METALS:
        light, mid, dark, _ = METALS[tint]
        col = ImageOps.colorize(gray, black=dark, mid=mid, white=light)
    elif tint == "Weiß":
        col = ImageOps.colorize(gray, black=(170, 170, 175), white=(255, 255, 255))
    else:
        col = ImageOps.colorize(gray, black=(20, 22, 18), white=(80, 85, 70))
    col = col.convert("RGBA")
    col.putalpha(alpha)
    return col


def _draw_custom(img, path, cx, cy, size, tint, k):
    if not path or not os.path.exists(path):
        return
    try:
        sym = Image.open(path).convert("RGBA")
    except OSError:
        return
    # Ohne echte Transparenz: weißen Hintergrund entfernen
    if sym.getchannel("A").getextrema() == (255, 255):
        gray = ImageOps.grayscale(sym)
        sym.putalpha(gray.point(lambda v: 0 if v > 235 else 255))
    bbox = sym.getbbox()
    if bbox:
        sym = sym.crop(bbox)
    sym = _tint(sym, tint)
    target_h = 110 * k * size
    f = target_h / sym.height
    sym = sym.resize((max(int(sym.width * f), 1), max(int(target_h), 1)), Image.LANCZOS)
    # Kontur + Schatten
    a = sym.getchannel("A")
    out = Image.new("RGBA", sym.size, (0, 0, 0, 0))
    pad = int(6 * k)
    canvas = Image.new("RGBA", (sym.width + 2 * pad, sym.height + 2 * pad), (0, 0, 0, 0))
    big_a = Image.new("L", canvas.size, 0)
    big_a.paste(a, (pad, pad))
    sh = ImageChops.offset(big_a.filter(ImageFilter.GaussianBlur(k * 1.8)), int(k), int(k * 1.4))
    canvas.paste((0, 0, 0, 255), (0, 0), sh.point(lambda v: int(v * 0.5)))
    if tint != "Original":
        edge = big_a.filter(ImageFilter.GaussianBlur(k * 0.8)).point(lambda v: 255 if v > 10 else v * 25)
        canvas.paste((60, 40, 10, 255), (0, 0), edge)
    canvas.alpha_composite(sym, (pad, pad))
    del out
    img.alpha_composite(canvas, (int(cx - canvas.width / 2), int(cy - canvas.height / 2)))


def _draw_text(img, text, pos, color, size, k, W, H, inner):
    if not text:
        return
    col = _hex(color)
    fsize = 30 * k * size
    font = _font(fsize)
    d = ImageDraw.Draw(img)

    def put(t, cx, cy):
        bb = d.textbbox((0, 0), t, font=font, anchor="mm")
        for dx, dy, f in ((k, k * 1.3, (0, 0, 0, 150)),):
            d.text((cx + dx, cy + dy), t, font=font, fill=f, anchor="mm")
        d.text((cx, cy), t, font=font, fill=col + (255,), anchor="mm",
               stroke_width=max(int(k * 0.9), 1), stroke_fill=tuple(max(c - 110, 0) for c in col) + (255,))
        return bb

    x0, x1 = inner
    if pos == "Links und rechts":
        put(text, x0 + (x1 - x0) * 0.2, H / 2)
        put(text, x0 + (x1 - x0) * 0.8, H / 2)
    elif pos == "Unten":
        put(text, W / 2, H * 0.80)
    elif pos == "Oben":
        put(text, W / 2, H * 0.22)
    else:
        put(text, W / 2, H / 2)


# ------------------------------------------------------------- Hintergrund
def _stripes(item):
    st = [s for s in item.get("bg_stripes", []) if s.get("width", 0) > 0] or [{"color": "#555555", "width": 1}]
    if item.get("bg_mirror"):
        st = st + st[-2::-1]
    return st


def _background(item, W, H, k):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    st = _stripes(item)
    total = sum(s["width"] for s in st)
    vertical = item.get("bg_vertical", True)
    span = W if vertical else H
    pos = 0.0
    for s in st:
        w = s["width"] / total * span
        if vertical:
            d.rectangle([round(pos), 0, round(pos + w), H], fill=_hex(s["color"]) + (255,))
        else:
            d.rectangle([0, round(pos), W, round(pos + w)], fill=_hex(s["color"]) + (255,))
        pos += w
    eff = item.get("bg_effect", "Einfarbig")
    if "Strahlen" in eff:
        rays = Image.new("L", (W, H), 0)
        rd = ImageDraw.Draw(rays)
        cx, cy, R = W / 2, H / 2, W
        n = 36
        for i in range(n):
            if i % 2:
                continue
            a0 = math.radians(i * 360 / n)
            a1 = math.radians((i + 1) * 360 / n)
            rd.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                        (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=38)
        fade = Image.radial_gradient("L").resize((W, H)).point(lambda v: 255 - v)
        rays = ImageChops.multiply(rays, fade)
        img.paste((255, 235, 170, 255), (0, 0), rays)
    if "Verlauf" in eff:
        g = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(v * 0.45))
        img.paste((0, 0, 0, 255), (0, 0), g)
    vig = float(item.get("bg_vignette", 0.3))
    if vig > 0:
        rg = Image.radial_gradient("L").resize((W, H))
        rg = rg.point(lambda v: int(max(0, v - 110) / 145 * 200 * vig))
        img.paste((0, 0, 0, 255), (0, 0), rg)
    return img


def _edges(img, item, W, H, k):
    d = ImageDraw.Draw(img)
    ew = W * float(item.get("edge_width", 6)) / 100
    if ew <= 0:
        return 0, W
    col = _hex(item.get("edge_color", "#003399"))
    d.rectangle([0, 0, ew, H], fill=col + (255,))
    d.rectangle([W - ew, 0, W, H], fill=col + (255,))
    x0, x1 = ew, W - ew
    if item.get("edge_black", True):
        bw = 5 * k
        d.rectangle([x0, 0, x0 + bw, H], fill=(14, 14, 14, 255))
        d.rectangle([x1 - bw, 0, x1, H], fill=(14, 14, 14, 255))
        x0, x1 = x0 + bw, x1 - bw
    if item.get("edge_gold", False):
        gw = 2.5 * k
        gold = METALS["Gold"][1]
        d.rectangle([x0 + k, 0, x0 + k + gw, H], fill=gold + (255,))
        d.rectangle([x1 - k - gw, 0, x1 - k, H], fill=gold + (255,))
        x0, x1 = x0 + k * 2 + gw, x1 - k * 2 - gw
    return x0, x1


def _gold_bars(img, W, H, k, x0, x1):
    bh = 3.5 * k
    grad = _metal_gradient("Gold").resize((int(x1 - x0), max(int(bh), 1)))
    img.paste(grad, (int(x0), 0))
    img.paste(grad, (int(x0), int(H - bh)))


# ------------------------------------------------------------- Stoff
TEXTURES = ["Seide", "Grosgrain", "Satin", "Samt", "Leinen", "Köper (diagonal)", "Glatt"]


def _tile(tile, W, H):
    out = Image.new(tile.mode, (W, H))
    for y in range(0, H, tile.height):
        for x in range(0, W, tile.width):
            out.paste(tile, (x, y))
    return out


def _rows(H, period, fn):
    col = Image.new("L", (1, H))
    for y in range(H):
        col.putpixel((0, y), int(max(0, min(255, fn((y % period) / period)))))
    return col


def apply_texture(img, style="Seide", strength=0.7, k=2):
    """Legt eine Stoffstruktur über das Bild (RGBA). k = Pixel pro Grundeinheit."""
    if strength <= 0 or style == "Glatt" and strength <= 0:
        return img
    W, H = img.size
    white = (255, 255, 255, 255)
    black = (0, 0, 0, 255)
    s = strength

    def shade(light=None, dark=None):
        if dark is not None:
            img.paste(black, (0, 0), dark)
        if light is not None:
            img.paste(white, (0, 0), light)

    if style == "Seide":
        p = max(int(2.2 * k), 2)
        ribs = _rows(H, p, lambda t: (0.5 + 0.5 * math.sin(2 * math.pi * t)) * 60 * s).resize((W, H))
        noise = Image.effect_noise((max(W // 12, 1), H), 60).resize((W, H), Image.BILINEAR)
        shade(noise.point(lambda v: int(max(0, v - 128) * 0.35 * s)),
              ImageChops.add(ribs, noise.point(lambda v: int(max(0, 128 - v) * 0.35 * s))))
    elif style == "Grosgrain":
        p = max(int(4.5 * k), 3)
        dark = _rows(H, p, lambda t: (t ** 1.5) * 120 * s).resize((W, H))
        light = _rows(H, p, lambda t: max(0.0, 0.35 - t) / 0.35 * 70 * s).resize((W, H))
        noise = Image.effect_noise((max(W // 6, 1), max(H // 2, 1)), 50).resize((W, H), Image.BILINEAR)
        shade(light, ImageChops.add(dark, noise.point(lambda v: int(abs(v - 128) * 0.3 * s))))
    elif style == "Satin":
        # glatt, mit breitem diagonalem Glanz und feinen Linien
        fine = _rows(H, max(int(1.2 * k), 2), lambda t: (t > 0.5) * 18 * s).resize((W, H))
        g = Image.linear_gradient("L").rotate(-60, expand=True).resize((W, H))
        sheen = g.point(lambda v: int(max(0.0, 1 - abs(v - 120) / 40) * 120 * s))
        sheen2 = g.point(lambda v: int(max(0.0, 1 - abs(v - 175) / 25) * 70 * s))
        shade(ImageChops.add(sheen, sheen2), fine)
    elif style == "Samt":
        noise = Image.effect_noise((W // 2 or 1, H // 2 or 1), 90).resize((W, H), Image.BILINEAR)
        noise = noise.filter(ImageFilter.GaussianBlur(k * 0.6))
        shade(noise.point(lambda v: int(max(0, v - 140) * 0.5 * s)),
              Image.new("L", (W, H), int(55 * s)))
        rg = Image.radial_gradient("L").resize((W, H))
        img.paste(black, (0, 0), rg.point(lambda v: int(max(0, v - 90) / 165 * 110 * s)))
    elif style == "Leinen":
        p = max(int(2.6 * k), 2)
        h_rows = _rows(H, p, lambda t: (t > 0.55) * 45 * s).resize((W, H))
        v_cols = _rows(W, p, lambda t: (t > 0.55) * 35 * s).resize((H, W)).transpose(Image.Transpose.ROTATE_90)
        v_cols = v_cols.resize((W, H))
        noise = Image.effect_noise((max(W // 3, 1), max(H // 3, 1)), 70).resize((W, H), Image.BILINEAR)
        shade(noise.point(lambda v: int(max(0, v - 150) * 0.6 * s)),
              ImageChops.add(ImageChops.add(h_rows, v_cols), noise.point(lambda v: int(max(0, 110 - v) * 0.5 * s))))
    elif style == "Köper (diagonal)":
        p = max(int(4 * k), 4)
        tile = Image.new("L", (p, p), 0)
        td = ImageDraw.Draw(tile)
        for off in (-p, 0, p):
            td.line([(off, p), (off + p, 0)], fill=int(90 * s), width=max(int(k * 0.9), 1))
        dark = _tile(tile, W, H)
        light = ImageChops.offset(dark, max(int(k * 0.8), 1), 0).point(lambda v: int(v * 0.6))
        shade(light, dark)
    # Wölbung und Webkante (für alle Texturen)
    g = Image.linear_gradient("L").resize((W, H))
    img.paste(white, (0, 0), g.point(lambda v: int(max(0, 90 - v) * 0.6 * s)))
    img.paste(black, (0, 0), g.point(lambda v: int(max(0, v - 170) * 0.9 * s)))
    if style != "Glatt":
        d = ImageDraw.Draw(img)
        for y in (0, H - 1):
            d.line([(0, y), (W, y)], fill=(0, 0, 0, int(120 * s)), width=max(int(k * 1.2), 1))
    return img


def _fabric(img, strength, k, style="Seide"):
    return apply_texture(img, style, strength, k)


# --------------------------------------------------------------- Haupt
def _star_positions(layout, n, r, oy, scx2, x0, x1, H):
    pts = []
    if layout == "Reihe":
        gap = r * 2.3
        pts = [(scx2 + (i - (n - 1) / 2) * gap, H / 2 + oy) for i in range(n)]
    elif layout == "1 oben, 2 unten":
        rows, i, row = [], 0, 1
        while i < n:
            rows.append(min(row, n - i))
            i += row
            row += 1
        top = H / 2 - (len(rows) - 1) * r * 1.0 + oy
        for ri, cnt in enumerate(rows):
            for j in range(cnt):
                pts.append((scx2 + (j - (cnt - 1) / 2) * r * 2.2, top + ri * r * 2.0))
    elif layout == "Links und rechts":
        per = max(1, math.ceil(n / 2))
        for side in (-1, 1):
            for j in range(per):
                col = j % 2
                x = (x0 + r * (1.8 + col * 2.1)) if side < 0 else (x1 - r * (1.8 + col * 2.1))
                y = H / 2 + (j - (per - 1) / 2) * (H * 0.75 / max(per, 1)) + oy
                pts.append((x, y))
    elif layout == "Kreis (Europa)":
        R = H * 0.33
        for i in range(n):
            a = math.radians(-90 + i * 360 / n)
            pts.append((scx2 + R * math.cos(a), H / 2 + oy + R * math.sin(a)))
    elif layout == "Unter dem Kranz":
        gap = r * 2.4
        pts = [(scx2 + (i - (n - 1) / 2) * gap, H * 0.86 + oy) for i in range(n)]
    return pts


def _overlap(pts, r, wmask):
    """Anteil der Sternflächen, der auf dem Kranz liegt."""
    if wmask is None:
        return 0.0
    hits = total = 0
    for x, y in pts:
        rr = r * 0.85 / 4
        box = (int(x / 4 - rr), int(y / 4 - rr), int(x / 4 + rr) + 1, int(y / 4 + rr) + 1)
        crop = wmask.crop(box)
        hist = crop.histogram()
        hits += hist[255]
        total += max(sum(hist), 1)
    return hits / max(total, 1)


def _fit_stars(layout, n, r, oy, scx2, x0, x1, H, k, wmask, auto=True):
    pts = _star_positions(layout, n, r, oy, scx2, x0, x1, H)
    if not auto or wmask is None or _overlap(pts, r, wmask) < 0.01:
        return pts, r
    best = (_overlap(pts, r, wmask), pts, r)
    for f in (0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55):
        for dy in (0, -4, -8, -12, -16, 4, 8):
            rr = r * f
            p = _star_positions(layout, n, rr, oy + dy * k, scx2, x0, x1, H)
            ov = _overlap(p, rr, wmask)
            if ov < 0.01:
                return p, rr
            if ov < best[0]:
                best = (ov, p, rr)
    return best[1], best[2]


def render_badge(item, scale=1, base_dir=""):
    """Gibt ein RGBA-Bild zurück, Größe 440*scale × 152*scale."""
    k = scale * SS
    W, H = BASE_W * k, BASE_H * k
    img = _background(item, W, H, k)
    x0, x1 = _edges(img, item, W, H, k)
    if item.get("gold_bars"):
        _gold_bars(img, W, H, k, x0, x1)
    cx = W / 2

    # Kranz
    wreath = item.get("wreath", False)
    wsize = float(item.get("wreath_size", 1.0))
    wmask = None
    if wreath:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _draw_wreath(layer, cx, H * 0.78 + float(item.get("wreath_y", 0)) * k, wsize,
                     item.get("wreath_metal", "Gold"), k)
        img.alpha_composite(layer)
        # Belegte Fläche des Kranzes (etwas Abstand), damit Sterne ihm ausweichen
        wmask = layer.getchannel("A").point(lambda v: 255 if v > 60 else 0)
        wmask = wmask.resize((W // 4, H // 4), Image.BILINEAR).point(lambda v: 255 if v > 20 else 0)

    # Symbol
    sym = item.get("symbol", "Keins")
    ssize = float(item.get("symbol_size", 1.0))
    sy = H / 2 + float(item.get("symbol_y", 0)) * k
    scx = cx + float(item.get("symbol_x", 0)) * k
    if sym == "Rotes Kreuz":
        _draw_cross(img, scx, sy, ssize, k)
    elif sym == "Stern (groß)":
        _draw_star(img, scx, sy, 30 * k * ssize, item.get("star_metal", "Gold"), k)
    elif sym == "Eichenlaub-Zweig":
        _draw_oak_cluster(img, scx, sy, ssize, item.get("wreath_metal", "Gold"), k)
    elif sym == "Eigenes Bild":
        path = item.get("symbol_file", "")
        if path and not os.path.isabs(path):
            path = os.path.join(base_dir, path)
        _draw_custom(img, path, scx, sy, ssize, item.get("symbol_tint", "Original"), k)

    # Sterne
    n = int(item.get("stars", 0))
    if n > 0:
        metal = item.get("star_metal", "Gold")
        r = 20 * k * float(item.get("star_size", 1.0))
        oy = float(item.get("star_y", 0)) * k
        scx2 = cx + float(item.get("star_x", 0)) * k
        layout = item.get("star_layout", "Reihe")
        pts, r = _fit_stars(layout, n, r, oy, scx2, x0, x1, H, k, wmask,
                            auto=item.get("star_avoid", True))
        for x, y in pts:
            _draw_star(img, x, y, r, metal, k)

    _draw_text(img, item.get("text", ""), item.get("text_pos", "Mitte"), item.get("text_color", "#d4af37"),
               float(item.get("text_size", 1.0)), k, W, H, (x0, x1))

    img = _fabric(img, float(item.get("fabric", 0.7)), k, item.get("texture", "Seide"))
    return img.resize((W // SS, H // SS), Image.LANCZOS)


# ------------------------------------------------------------- Vorlagen
def _b(**kw):
    d = default_badge(kw.pop("name"))
    d.update(kw)
    return d


def presets():
    out = {}
    out["Kampagne"] = _b(name="Kampagne", bg_stripes=[{"color": "#800020", "width": 14},
                         {"color": "#ff8000", "width": 72}, {"color": "#ffffff", "width": 14}],
                         edge_width=0, edge_black=False)
    out["Teamkill (TK)"] = _b(name="Teamkill", bg_stripes=[{"color": "#5b2a86", "width": 1}],
                              edge_color="#ffffff", edge_width=5, edge_black=False,
                              text="TK", text_pos="Links und rechts", text_size=1.4)
    for h, n in ((100, 1), (200, 2), (300, 3), (400, 4)):
        out[f"Stunden {h}"] = _b(name=f"Stunden {h}", bg_stripes=_gold_lines(n), edge_color="#003399")
    five = _gold_lines(5)
    out["Stunden 500"] = _b(name="Stunden 500", bg_stripes=five, wreath=True)
    out["Stunden 1000"] = _b(name="Stunden 1000", bg_stripes=five, wreath=True, stars=1, star_y=-8)
    out["Stunden 2000"] = _b(name="Stunden 2000", bg_stripes=five, wreath=True, stars=3,
                             star_layout="1 oben, 2 unten", star_y=-16, star_size=0.85)
    san = dict(bg_stripes=[{"color": "#f4f4f4", "width": 1}], edge_color="#2e6b3a", wreath=True,
               symbol="Rotes Kreuz", symbol_y=-14, symbol_size=0.9)
    out["Kampfsanitäter"] = _b(name="Kampfsanitäter", **san)
    san.update(wreath_y=-14, symbol_y=-34, wreath_size=0.85, symbol_size=0.8)
    out["Kampfsanitäter 1 Stern"] = _b(name="Kampfsanitäter 1 Stern", stars=1, star_layout="Unter dem Kranz",
                                       star_size=0.7, **san)
    out["Kampfsanitäter 2 Sterne"] = _b(name="Kampfsanitäter 2 Sterne", stars=2, star_layout="Unter dem Kranz",
                                        star_size=0.7, **san)
    out["Hervorragende Dienste"] = _b(name="Hervorragende Dienste", bg_stripes=[{"color": "#003399", "width": 1}],
                                      edge_color="#ffffff", edge_width=5, edge_gold=True,
                                      stars=12, star_layout="Kreis (Europa)", star_size=0.62)
    aus = [{"color": "#001177", "width": 2}, {"color": "#dfdfdf", "width": 2}, {"color": "#a20a29", "width": 3}]
    stufen = [("Stern", dict(stars=1)), ("Sterne", dict(stars=2)), ("Sterne", dict(stars=3)),
              ("Eichenlaub", dict(symbol="Eichenlaub-Zweig")),
              ("Eichenlaub + Stern", dict(symbol="Eichenlaub-Zweig", symbol_size=0.9, symbol_x=-28, stars=1, star_x=30))]
    for i, (_, extra) in enumerate(stufen, 1):
        e = dict(extra)
        out[f"Ausbilder Stufe {i}"] = _b(name=f"Ausbilder Stufe {i}", bg_stripes=aus, bg_vertical=False,
                                         bg_mirror=True, edge_width=0, edge_black=False, **e)
    out["Leerer Rahmen (pompös)"] = _b(name="Pompös", bg_stripes=[{"color": "#13294b", "width": 1}],
                                       bg_effect="Strahlen", bg_vignette=0.6, edge_black=True, edge_gold=True,
                                       gold_bars=True, wreath=True, stars=6, star_layout="Links und rechts",
                                       star_metal="Weiß")
    return out


def _gold_lines(n, base="#4b5320", gold="#d4af37"):
    """Oliver Grund mit n goldenen Linien in der Mitte (Stundenreihe)."""
    st = [{"color": base, "width": 14}]
    for i in range(n):
        st.append({"color": gold, "width": 2})
        st.append({"color": base, "width": 3 if i < n - 1 else 14})
    return st
