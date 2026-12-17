"""Zeichnet Ordensbänder (Ribbons) und Ribbon-Leisten als Pillow-Bilder.

Wird vom Fenster-Programm (ribbon_designer.py) benutzt, funktioniert aber
auch allein, z. B. für Stapel-Export per Skript.
"""
from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

# Grundmaß eines Bandes in Pixeln (vor Skalierung). 3:1-ähnlich wie bei
# US-/Bundeswehr-Bandschnallen.
BASE_W = 105
BASE_H = 32
SUPERSAMPLE = 4

METALS = {
    # Name: (hell, mittel, dunkel, Kontur)
    "Bronze": ((240, 190, 130), (176, 116, 58), (100, 60, 25), (60, 35, 12)),
    "Silber": ((255, 255, 255), (190, 195, 205), (110, 115, 125), (60, 62, 70)),
    "Gold": ((255, 245, 170), (222, 176, 48), (140, 95, 10), (85, 55, 5)),
}

TEXTURES = ["Standard", "Seide", "Grosgrain", "Satin", "Samt", "Leinen", "Köper (diagonal)", "Glatt"]
DEVICE_TYPES = ["Keine", "Stern", "Eichenlaub", "Eichenlaub + Stern"]
FRAME_TYPES = ["Kein", "Gold", "Silber", "Bronze"]


def default_ribbon(name="Neues Band"):
    return {
        "name": name,
        "stripes": [
            {"color": "#1f3a93", "width": 3},
            {"color": "#ffffff", "width": 1},
            {"color": "#c0392b", "width": 2},
        ],
        "mirror": True,
        "device": "Keine",
        "count": 1,
        "metal": "Gold",
        "frame": "Kein",
        "shine": 0.6,
        "texture": "Standard",
    }


# ----------------------------------------------------------------- Hilfen
def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _metal_gradient(size, metal, angle=-35):
    """Metallischer Verlauf (hell oben links -> dunkel unten rechts)."""
    light, mid, dark, _ = METALS[metal]
    w, h = size
    grad = Image.new("RGB", (w, h))
    px = grad.load()
    rad = math.radians(angle)
    cx, cy = math.cos(rad), math.sin(rad)
    span = abs(cx) * w + abs(cy) * h or 1
    for y in range(h):
        for x in range(w):
            t = ((x * cx - y * cy) + abs(cy) * h) / span
            t = min(max(t, 0.0), 1.0)
            # Glanzband in der Mitte für Metallwirkung
            if t < 0.35:
                col = _lerp(light, mid, t / 0.35 * 0.7)
            elif t < 0.5:
                col = _lerp(light, mid, 0.7 - (t - 0.35) / 0.15 * 0.5)
            else:
                col = _lerp(mid, dark, (t - 0.5) / 0.5 * 0.8)
            px[x, y] = col
    return grad


def _paste_metal(img, mask, metal, outline_width):
    """Füllt die Maske metallisch, mit dunkler Kontur und Schlagschatten."""
    _, _, _, edge = METALS[metal]
    w, h = img.size
    # Schatten
    shadow = mask.filter(ImageFilter.GaussianBlur(outline_width * 1.5))
    shadow = ImageChops.offset(shadow, outline_width, outline_width)
    black = Image.new("RGBA", (w, h), (0, 0, 0, 255))  # deckend, Stärke über die Maske
    img.paste(black, (0, 0), shadow.point(lambda v: v * 0.6 * 150 / 255))
    # Kontur: Maske etwas vergrößert
    grown = mask.filter(ImageFilter.GaussianBlur(outline_width * 0.6)).point(
        lambda v: 255 if v > 8 else int(v * 30))
    img.paste(Image.new("RGBA", (w, h), edge + (255,)), (0, 0), grown)
    # Metallfüllung
    bbox = mask.getbbox()
    if not bbox:
        return
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    grad = _metal_gradient((48, 48), metal)
    grad = grad.resize((bw, bh), Image.BILINEAR)
    full = Image.new("RGBA", (w, h))
    full.paste(grad, bbox[:2])
    img.paste(full, (0, 0), mask)


# ---------------------------------------------------------------- Formen
def _star_points(cx, cy, r_out, r_in=None, n=5, rot=-90):
    r_in = r_in or r_out * 0.40
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _leaf_points(bx, by, length, width, angle, lobes=3):
    """Eichenblatt mit gewelltem Rand. (bx,by)=Stielansatz, angle in Grad."""
    pts_l, pts_r = [], []
    steps = 60
    for i in range(steps + 1):
        u = i / steps
        base = math.sin(math.pi * min(u * 1.08, 1.0)) ** 0.9
        lobe = 0.55 + 0.45 * abs(math.sin(lobes * math.pi * u + 0.3))
        hw = width / 2 * base * lobe
        pts_l.append((u * length, -hw))
        pts_r.append((u * length, hw))
    pts = pts_l + pts_r[::-1]
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    return [(bx + x * ca - y * sa, by + x * sa + y * ca) for x, y in pts]


def _draw_star(mask_draw, cx, cy, r):
    mask_draw.polygon(_star_points(cx, cy, r), fill=255)


def _oak_geometry(cx, cy, size):
    """Eichenlaub-Zweig, waagerecht wie bei US-Bändern: 3 Blätter, 2 Eicheln.
    Gibt (Polygone, Ellipsen, Adern) zurück."""
    stem_x = cx - size * 0.48
    leaves = [(-32, 0.78), (0, 0.95), (32, 0.78)]
    polys, veins = [], []
    for ang, ln in leaves:
        L, W = size * ln, size * 0.36 * ln
        polys.append(_leaf_points(stem_x, cy, L, W, ang, lobes=4))
        a = math.radians(ang)
        veins.append([(stem_x + L * 0.12 * math.cos(a), cy + L * 0.12 * math.sin(a)),
                      (stem_x + L * 0.85 * math.cos(a), cy + L * 0.85 * math.sin(a))])
    ellipses = []
    for dy in (-0.21, 0.21):
        ax, ay, r = stem_x + size * 0.02, cy + size * dy, size * 0.10
        ellipses.append([ax - r * 1.15, ay - r * 0.85, ax + r * 0.9, ay + r * 0.85])
    stem = [(stem_x - size * 0.14, cy + size * 0.10), (stem_x + size * 0.1, cy)]
    return polys, ellipses, veins, stem


def _device_items(size, device, count):
    w, h = size
    count = max(1, int(count))
    items = []
    if device == "Stern":
        items = ["star"] * count
    elif device == "Eichenlaub":
        items = ["oak"] * count
    elif device == "Eichenlaub + Stern":
        items = ["oak"] * count + ["star"]
    widths = {"star": h * 0.66, "oak": h * 0.95}
    gap = h * 0.06
    total = sum(widths[i] for i in items) + gap * (len(items) - 1) if items else 0
    scale = min(1.0, (w * 0.92) / total) if total else 1
    x = (w - total * scale) / 2
    out = []
    for it in items:
        iw = widths[it] * scale
        out.append((it, x + iw / 2, h / 2, iw))
        x += iw + gap * scale
    return out


def _paste_devices(img, offset, area, device, count, metal, ow):
    W, H = img.size
    ox, oy = offset
    edge = METALS[metal][3] + (255,)
    for kind, cx, cy, iw in _device_items(area, device, count):
        cx += ox
        cy += oy
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        veins = []
        if kind == "star":
            md.polygon(_star_points(cx, cy + iw * 0.03, iw / 2), fill=255)
        else:
            polys, ells, veins, stem = _oak_geometry(cx, cy, iw * 0.95)
            md.line(stem, fill=255, width=max(int(iw * 0.08), 1))
            for p in polys:
                md.polygon(p, fill=255)
            for e in ells:
                md.ellipse(e, fill=255)
        _paste_metal(img, mask, metal, ow)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))  # Details überblenden statt Pixel zu ersetzen
        if kind == "star":
            # Mittelgrate für plastische Wirkung
            d = ImageDraw.Draw(ov)
            pts = _star_points(cx, cy + iw * 0.03, iw / 2)
            for i in range(0, 10, 2):
                d.line([(cx, cy + iw * 0.03), pts[i]], fill=edge[:3] + (90,), width=max(ow // 2, 1))
        else:
            d = ImageDraw.Draw(ov)
            for v in veins:
                d.line(v, fill=edge, width=max(int(ow * 0.7), 1))
            polys, ells, _, _ = _oak_geometry(cx, cy, iw * 0.95)
            for e in ells:  # Eichelhütchen
                x0, y0, x1, y1 = e
                d.chord([x0, y0, x1, y1], 90, 270, fill=edge[:3] + (140,))
        img.alpha_composite(ov)


# --------------------------------------------------------------- Ribbon
def stripe_layout(ribbon):
    stripes = [s for s in ribbon.get("stripes", []) if s.get("width", 0) > 0]
    if not stripes:
        stripes = [{"color": "#808080", "width": 1}]
    if ribbon.get("mirror", True) and len(stripes) > 0:
        # Spiegeln: der letzte Streifen ist die Mitte
        stripes = stripes + stripes[-2::-1]
    return stripes


def render_ribbon(ribbon, scale=4):
    """Gibt ein RGBA-Bild des Bandes zurück. Größe: BASE_W*scale x BASE_H*scale."""
    ss = SUPERSAMPLE
    W, H = BASE_W * scale * ss, BASE_H * scale * ss
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    stripes = stripe_layout(ribbon)
    total = sum(s["width"] for s in stripes)
    x = 0.0
    for s in stripes:
        sw = s["width"] / total * W
        d.rectangle([round(x), 0, round(x + sw), H], fill=_hex(s["color"]) + (255,))
        x += sw

    texture = ribbon.get("texture", "Standard")
    # Seidenrippen-Struktur (feine waagerechte Rillen)
    ribs = Image.new("L", (W, H), 0)
    rd = ImageDraw.Draw(ribs)
    step = max(int(H / 40), 2)
    for yy in range(0, H, step * 2):
        rd.rectangle([0, yy, W, yy + step - 1], fill=22)
    if texture == "Standard":
        img.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), ribs)
    else:
        import badge_render
        badge_render.apply_texture(img, texture, 0.4 + 0.6 * float(ribbon.get("shine", 0.6)), scale * ss / 3)

    # Wölbung: oben heller, unten dunkler
    shine = float(ribbon.get("shine", 0.6))
    light = Image.new("L", (1, H))
    dark = Image.new("L", (1, H))
    for yy in range(H):
        t = yy / (H - 1)
        light.putpixel((0, yy), int(max(0.0, 0.45 - t) / 0.45 * 110 * shine))
        dark.putpixel((0, yy), int(max(0.0, t - 0.55) / 0.45 * 120 * shine))
    img.paste(Image.new("RGBA", (W, H), (255, 255, 255, 255)), (0, 0), light.resize((W, H)))
    img.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), dark.resize((W, H)))

    # Rahmen
    frame = ribbon.get("frame", "Kein")
    fw = int(H * 0.09)
    if frame in METALS:
        fmask = Image.new("L", (W, H), 0)
        fd = ImageDraw.Draw(fmask)
        fd.rectangle([0, 0, W - 1, H - 1], fill=255)
        fd.rectangle([fw, fw, W - 1 - fw, H - 1 - fw], fill=0)
        grad = _metal_gradient((96, 32), frame, angle=-10).resize((W, H), Image.BILINEAR)
        img.paste(grad, (0, 0), fmask)
        inner = ImageDraw.Draw(img)
        inner.rectangle([fw, fw, W - 1 - fw, H - 1 - fw],
                        outline=METALS[frame][3] + (255,), width=max(ss, 1))
    # dunkle Außenkante
    d.rectangle([0, 0, W - 1, H - 1], outline=(20, 20, 20, 255), width=max(int(ss * scale / 2), 1))

    # Auflagen (Sterne / Eichenlaub)
    device = ribbon.get("device", "Keine")
    if device != "Keine":
        inset = fw if frame in METALS else 0
        area = (W - 2 * inset, H - 2 * inset)
        _paste_devices(img, (inset, inset), area, device, ribbon.get("count", 1),
                       ribbon.get("metal", "Gold"), max(int(scale * ss * 0.45), 1))

    return img.resize((W // ss, H // ss), Image.LANCZOS)


# ---------------------------------------------------------- Ribbon-Leiste
def render_rack(ribbons, per_row=3, scale=4, gap=1, background=None):
    """Ordnet Bänder wie an der Uniform an: volle Reihen unten, die
    unvollständige Reihe oben und mittig. Das erste Band ist das höchste
    (oben links)."""
    if not ribbons:
        return Image.new("RGBA", (BASE_W * scale, BASE_H * scale), (0, 0, 0, 0))
    imgs = [render_ribbon(r, scale) for r in ribbons]
    rw, rh = imgs[0].size
    g = gap * scale
    per_row = max(1, int(per_row))
    n = len(imgs)
    first = n % per_row or per_row
    rows = [imgs[:first]]
    i = first
    while i < n:
        rows.append(imgs[i:i + per_row])
        i += per_row
    W = per_row * rw + (per_row - 1) * g
    H = len(rows) * rh + (len(rows) - 1) * g
    bg = (0, 0, 0, 0) if background is None else _hex(background) + (255,)
    out = Image.new("RGBA", (W, H), bg)
    y = 0
    for row in rows:
        row_w = len(row) * rw + (len(row) - 1) * g
        x = (W - row_w) // 2
        for im in row:
            out.alpha_composite(im, (x, y))
            x += rw + g
        y += rh + g
    return out


# Beispiel-Vorlagen (frei erfunden, nicht an echte Orden gebunden)
PRESETS = {
    "Einsatzband": {
        "name": "Einsatzband",
        "stripes": [{"color": "#2e4a2e", "width": 3}, {"color": "#d4af37", "width": 1},
                    {"color": "#000000", "width": 1}, {"color": "#d4af37", "width": 2}],
        "mirror": True, "device": "Stern", "count": 2, "metal": "Bronze",
        "frame": "Kein", "shine": 0.6},
    "Tapferkeit": {
        "name": "Tapferkeit",
        "stripes": [{"color": "#ffffff", "width": 1}, {"color": "#8b0000", "width": 4},
                    {"color": "#ffffff", "width": 1}, {"color": "#1c2f6b", "width": 2}],
        "mirror": True, "device": "Eichenlaub", "count": 1, "metal": "Silber",
        "frame": "Gold", "shine": 0.7},
    "Dienstzeit": {
        "name": "Dienstzeit",
        "stripes": [{"color": "#1c2f6b", "width": 2}, {"color": "#f1c40f", "width": 2},
                    {"color": "#1c2f6b", "width": 1}, {"color": "#f1c40f", "width": 1}],
        "mirror": True, "device": "Eichenlaub + Stern", "count": 1, "metal": "Gold",
        "frame": "Kein", "shine": 0.6},
    "Verwundung": {
        "name": "Verwundung",
        "stripes": [{"color": "#5b2c83", "width": 5}, {"color": "#ffffff", "width": 1}],
        "mirror": True, "device": "Keine", "count": 1, "metal": "Gold",
        "frame": "Kein", "shine": 0.6},
}
