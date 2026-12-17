"""Symbole für Waffengattungen und Totenköpfe als geprägte Metall-Abzeichen.

Jedes Symbol ist eine Liste einfacher Grundformen in einem Einheitsraster
(Mitte = 0/0, Gewehre ca. 200 breit, kompakte Symbole ca. 100 hoch). Daraus wird
eine Höhenkarte gebaut und wie ein geprägtes Metallabzeichen beleuchtet
(Fasen, erhabene Teile, Vertiefungen, Gravuren, Schatten).

Grundformen (Reihenfolge = Malreihenfolge, später gezeichnete Teile liegen oben):
  ("P", punkte, höhe)          Fläche in der Höhe 0..1 (Standard 0.6)
  ("L", punkte, breite, höhe)  dicke Linie
  ("H", punkte)                Loch (durchbrochen)
  ("R", punkte, tiefe)         Vertiefung (dunkler, wie eingeschlagen)
  ("D", punkte, breite, tiefe) Gravur-Linie
"""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter


# ---------------------------------------------------------------- Helfer
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ell(cx, cy, rx, ry, a0=0, a1=360, n=40):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rrect(x0, y0, x1, y1, r):
    r = max(min(r, (x1 - x0) / 2, (y1 - y0) / 2), 0.01)
    pts = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += ell(cx, cy, r, r, a, a + 90, 6)
    return pts


def mirror_x(pts):
    """Linke Hälfte (oben → unten) zu geschlossenem, symmetrischem Umriss ergänzen."""
    return pts + [(-x, y) for x, y in reversed(pts)]


def rot(pts, ang, cx=0, cy=0):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def P(p, h=0.6): return ("P", p, h)
def U(p, h=0.8): return ("P", p, h)          # erhabenes Teil
def L(p, w, h=0.6): return ("L", p, w, h)
def H(p): return ("H", p)
def R(p, d=0.5): return ("R", p, d)
def D(p, w=1.2, d=0.45): return ("D", p, w, d)


def slots(x0, x1, y0, y1, step, w, d=0.55):
    """Reihe kleiner Schlitze (Schiene, Handschutz, Kühlrippen)."""
    out, x = [], x0
    while x + w <= x1 + 0.01:
        out.append(R(rrect(x, y0, x + w, y1, min(w, y1 - y0) / 2.2), d))
        x += step
    return out


def _tf_prim(p, fn, wscale=1.0):
    q = list(p)
    q[1] = fn(p[1])
    if p[0] in ("L", "D"):
        q[2] = p[2] * wscale
    return tuple(q)


def rot_prims(prims, ang):
    return [_tf_prim(p, lambda pts: rot(pts, ang)) for p in prims]


def mirror_prims(prims):
    return [_tf_prim(p, lambda pts: [(-x, y) for x, y in pts]) for p in prims]


def place(prims, f=1.0, dx=0, dy=0, ang=0, mirror=False, dh=0.0):
    """Skalieren, drehen, verschieben; dh hebt/senkt die Höhe (für Ebenen)."""
    out = []
    for p in prims:
        pts = [(-x, y) for x, y in p[1]] if mirror else p[1]
        pts = rot(pts, ang) if ang else pts
        q = _tf_prim(p, lambda _, pts=pts: [(x * f + dx, y * f + dy) for x, y in pts], f)
        if q[0] == "P":
            q = (q[0], q[1], max(0.05, min(1.0, q[2] + dh)))
        elif q[0] == "L":
            q = (q[0], q[1], q[2], max(0.05, min(1.0, q[3] + dh)))
        out.append(q)
    return out


# ------------------------------------------------------------ Waffen
class _Ref:
    """Zeichnen in Pixel-Koordinaten einer Maßskizze; rechnet ins Einheitsraster um."""

    def __init__(self, cx, cy, sc, mirror=False):
        self.cx, self.cy, self.sc, self.mx = cx, cy, sc, -1 if mirror else 1

    def __call__(self, pts):
        return [((x - self.cx) * self.sc * self.mx, (y - self.cy) * self.sc) for x, y in pts]

    def r(self, x0, y0, x1, y1, rad=0):
        return self(rrect(x0, y0, x1, y1, rad) if rad else rect(x0, y0, x1, y1))

    def e(self, cx, cy, rx, ry, n=24):
        return self(ell(cx, cy, rx, ry, n=n))

    def w(self, v):
        return v * self.sc


def _plain(prims, h=0.66):
    """Nur Silhouette: keine Gravuren, Schlitze oder Stufen – eine glatte Metallfläche."""
    out = []
    for p in prims:
        if p[0] == "P":
            out.append(("P", p[1], h))
        elif p[0] == "L":
            out.append(("L", p[1], p[2], h))
        elif p[0] == "H":
            out.append(p)
    return out


def _rifle():
    """Sturmgewehr im M4-Stil (Maßskizze 403 px breit)."""
    f = _Ref(203, 80, 0.565)
    o = [
        # Schulterstütze, Puffertubus
        P(f([(26, 52), (110, 52), (110, 70), (88, 72), (87, 82), (82, 82), (81, 77), (66, 84), (65, 92), (60, 95),
             (58, 90), (29, 107), (26, 105)]), 0.62),
        R(f.r(33, 71, 57, 76, 2), 0.6),
        D(f([(30, 54), (30, 104)]), f.w(1.6), 0.35),
        P(f.r(108, 55, 124, 70), 0.56),
        # Griff
        P(f([(121, 82), (141, 86), (136, 104), (126, 129), (106, 125), (113, 108), (118, 94)]), 0.62),
        D(f([(116, 105), (133, 108)]), f.w(1.2), 0.3), D(f([(112, 116), (129, 119)]), f.w(1.2), 0.3),
        # Unteres Gehäuse mit Abzugsbügel und Magazinschacht
        P(f([(118, 68), (208, 68), (207, 92), (172, 98), (147, 99), (141, 90), (133, 85), (120, 82)]), 0.64),
        H(f([(147, 86), (168, 86), (170, 95), (150, 95)])),
        L(f([(155, 86), (154, 93)]), f.w(2.2), 0.55),
        D(f([(122, 70), (205, 70)]), f.w(1.2), 0.3),
        # Magazin (gebogen)
        P(f([(171, 95), (204, 92), (207, 110), (211, 130), (214, 151), (181, 154), (177, 131), (173, 111)]), 0.6),
        D(f([(174, 105), (206, 103)]), f.w(1.2), 0.3), D(f([(178, 135), (211, 133)]), f.w(1.2), 0.3),
        # Oberes Gehäuse, Auswurf, Schiene
        P(f.r(121, 46, 209, 70, 1), 0.68),
        R(f.r(166, 53, 204, 57, 1.5), 0.55), D(f([(124, 63), (160, 63), (165, 68)]), f.w(1.2), 0.35),
        P(f.r(125, 42, 208, 47), 0.72),
    ] + [R(f.r(x, 42.5, x + 2, 45.5), 0.35) for x in range(128, 206, 5)] + [
        # Rücklicht-Visier und Optik
        U(f.r(127, 37, 147, 45, 1), 0.78),
        U(f.r(160, 33, 197, 44, 1), 0.78),
        U(f.r(152, 22, 205, 36, 3), 0.86), R(f.e(202, 29, 2, 5, n=12), 0.6),
        D(f([(156, 29), (198, 29)]), f.w(1.0), 0.3),
        # Gasblock-Ring und Handschutz mit Rippen
        P(f.r(207, 49, 216, 70, 1), 0.7),
        P(f.r(218, 48, 288, 73, 3), 0.66),
    ] + [R(f.r(x, 49, x + 3, 52), 0.5) for x in range(222, 286, 6)] + \
        [R(f.r(x, 69, x + 3, 72), 0.5) for x in range(222, 286, 6)] + [
        D(f([(220, 60), (286, 60)]), f.w(1.0), 0.25),
        # Korn (Dreieck) mit Loch
        P(f([(289, 70), (291, 55), (298, 42), (304, 39), (307, 45), (305, 55), (313, 57), (313, 68), (310, 73),
             (305, 68), (295, 68), (293, 71)]), 0.72),
        H(f.r(296, 56, 303, 62)),
        # Lauf, Mündungsfeuerdämpfer
        P(f.r(312, 55, 361, 61.5), 0.66),
        P(f.r(359, 53, 380, 63.5, 1.5), 0.72),
        R(f.r(364, 56, 367, 60.5), 0.65), R(f.r(370, 56, 373, 60.5), 0.65),
    ]
    return o


def _sniper():
    """Scharfschützengewehr (Maßskizze 623 px breit)."""
    f = _Ref(308, 130, 0.4167)
    o = [
        # Schaft und Chassis bis zum Handschutz
        P(f([(68, 126), (84, 126), (86, 121), (212, 121), (218, 114), (395, 114), (398, 118), (398, 140),
             (395, 142), (291, 142), (291, 162), (262, 162), (262, 150), (238, 150), (235, 143), (160, 142),
             (149, 166), (86, 170), (83, 181), (68, 181)]), 0.62),
        U(f.r(68, 125, 77, 181, 2), 0.7),                                           # Schaftkappe
        U(f.r(95, 121, 190, 126), 0.68),                                            # Wangenauflage
        D(f([(220, 128), (392, 128)]), f.w(1.4), 0.3),
    ] + [R(f.r(x, 131, x + 12, 136, 2), 0.5) for x in range(300, 390, 18)] + [
        # Abzug
        L(f([(250, 151), (253, 158)]), f.w(3), 0.55),
        # Griff
        P(f([(205, 142), (227, 142), (213, 190), (191, 190)]), 0.62),
        D(f([(208, 160), (220, 160)]), f.w(1.4), 0.3), D(f([(204, 172), (216, 172)]), f.w(1.4), 0.3),
        # Monopod am Schaft
        L(f([(92, 168), (92, 186)]), f.w(4), 0.6), U(f.e(92, 188, 4, 3), 0.66),
        # Lauf, Mündungsbremse
        P(f.r(397, 124, 522, 134), 0.66),
        P(f.r(519, 117, 549, 139, 2), 0.72),
        R(f.r(526, 120, 531, 136, 1), 0.6), R(f.r(536, 120, 541, 136, 1), 0.6),
        # Zweibein
        P(f.r(358, 140, 374, 147, 1), 0.62),
        L(f([(363, 145), (357, 186)]), f.w(5), 0.62), L(f([(369, 145), (377, 186)]), f.w(5), 0.55),
        U(f.e(357, 188, 5, 3), 0.64), U(f.e(377, 188, 5, 3), 0.6),
        # Montage, Ringe
        P(f.r(225, 108, 350, 114), 0.64),
        P(f.r(236, 98, 246, 114, 1), 0.68), P(f.r(286, 98, 296, 114, 1), 0.68),
        # Zielfernrohr
        P(f([(188, 86), (195, 82), (214, 83), (216, 88), (300, 88), (338, 82), (355, 79), (355, 107),
             (338, 106), (300, 101), (216, 101), (214, 106), (195, 106), (188, 102)]), 0.8),
        U(f.r(254, 68, 268, 86, 2), 0.9), U(f.r(252, 84, 270, 88), 0.86),
        D(f([(256, 74), (266, 74)]), f.w(1.2), 0.35),
        D(f([(216, 88), (216, 101)]), f.w(1.4), 0.35), D(f([(338, 83), (338, 106)]), f.w(1.4), 0.35),
        R(f.e(353, 93, 2, 11, n=16), 0.5),
    ]
    return o


def _mg():
    """Leichtes MG im Minimi-Stil (Maßskizze 275 px breit, gespiegelt: Mündung rechts)."""
    f = _Ref(137, 58, 0.74, mirror=True)
    o = [
        # Schulterstütze
        P(f([(204, 42), (222, 48), (240, 55), (266, 46), (273, 44), (273, 81), (239, 81), (237, 72), (212, 70),
             (200, 63)]), 0.62),
        U(f.r(266, 44, 273, 81, 1), 0.7), D(f([(242, 60), (264, 52)]), f.w(1.0), 0.3),
        # Griff
        P(f([(178, 71), (191, 71), (201, 90), (197, 96), (186, 96), (181, 82)]), 0.62),
        D(f([(184, 82), (194, 81)]), f.w(1.0), 0.3), D(f([(187, 89), (197, 88)]), f.w(1.0), 0.3),
        # Gehäuse
        P(f([(140, 38), (200, 36), (208, 40), (214, 46), (214, 68), (178, 70), (165, 70), (140, 70)]), 0.66),
        H(f([(166, 70), (176, 70), (176, 77), (167, 77)])),
        L(f([(165, 69), (166, 79), (178, 79), (178, 70)]), f.w(2.4), 0.58),
        L(f([(172, 70), (173, 75)]), f.w(1.6), 0.55),
        U(f.e(201, 37, 5, 4), 0.78), R(f.e(201, 37, 2, 1.6, n=12), 0.6),            # Kimme
        D(f([(142, 48), (212, 48)]), f.w(1.0), 0.3),
        # Munitionsbehälter (Stoff/Box, abgerundet)
        P(f.r(140, 70, 166, 98, 7), 0.6), D(f([(142, 76), (164, 76)]), f.w(1.2), 0.35),
        U(f.r(147, 82, 159, 90, 2), 0.66),
        # Optik und Tragegriff
        U(f.r(150, 20, 196, 34, 2), 0.86), U(f.r(158, 17, 193, 20), 0.9), U(f.r(160, 33, 190, 40), 0.8),
        R(f.e(151, 27, 1.5, 5, n=12), 0.6),
        L(f([(113, 40), (118, 31), (127, 27), (136, 23)]), f.w(4.2), 0.78),
        U(f.e(137, 22, 4, 4), 0.84),
        # Vorderteil mit Schiene oben, Zweibein (eingeklappt) unten
        P(f([(66, 46), (85, 41), (140, 39), (140, 70), (72, 71), (68, 62)]), 0.64),
    ] + [R(f.r(x, 41.5, x + 3, 44.5), 0.4) for x in range(88, 138, 6)] + [
        P(f.r(70, 62, 146, 70, 2), 0.7),
    ] + [R(f.r(x, 64.5, x + 3, 67.5), 0.45) for x in range(100, 140, 5)] + [
        U(f.e(80, 65, 4, 3), 0.76), U(f.e(92, 65, 3, 3), 0.76),
        P(f.r(54, 54, 70, 60, 1), 0.66),                                            # Gasblock
        # Korn
        P(f.r(60, 33, 66, 47, 1), 0.72),
        # Lauf und Mündungsfeuerdämpfer
        P(f.r(18, 48.5, 66, 52.5), 0.66),
        P(f.r(2, 46, 21, 54.5, 1.5), 0.72),
        R(f.r(6, 48, 8, 52.5), 0.6), R(f.r(11, 48, 13, 52.5), 0.6),
    ]
    return o


def _rpg():
    """Panzerbüchse im RPG-7-Stil (Maßskizze 505 px breit)."""
    f = _Ref(251, 62, 0.437)
    o = [
        # Rohr mit Ringen
        P(f.r(88, 49, 352, 63), 0.62),
    ] + [D(f([(x, 49), (x, 63)]), f.w(2.5), 0.4) for x in (88, 100, 290, 310, 325, 340)] + [
        # Düse (Trichter hinten)
        P(f([(21, 33), (26, 35), (60, 44), (92, 48), (92, 64), (60, 69), (26, 80), (21, 82)]), 0.66),
        U(f.r(21, 33, 27, 82, 2), 0.74),
        D(f([(30, 58), (85, 56)]), f.w(1.4), 0.25),
        # Mittelteil mit Hitzeschutz
        U(f([(140, 54), (150, 45), (276, 45), (276, 64), (262, 70), (160, 70), (150, 64)]), 0.72),
        D(f([(160, 52), (268, 52)]), f.w(1.4), 0.3), D(f([(160, 62), (268, 62)]), f.w(1.4), 0.3),
        U(f.e(185, 66, 4, 3), 0.8), U(f.e(205, 66, 4, 3), 0.8),
        # Visier
        U(f.r(220, 40, 228, 46, 1), 0.82),
        U(f.r(140, 42, 150, 50, 1), 0.82),
        # Hinterer Griff
        P(f.r(150, 68, 168, 108, 2), 0.62), D(f([(153, 80), (165, 80)]), f.w(1.2), 0.3),
        # Vorderer Griff mit Abzugsbügel
        P(f([(238, 72), (258, 72), (258, 126), (241, 126), (240, 92)]), 0.62),
        L(f([(257, 88), (271, 88), (276, 70)]), f.w(3), 0.58),
        L(f([(250, 72), (247, 82)]), f.w(2.4), 0.55),
        D(f([(242, 100), (256, 100)]), f.w(1.2), 0.3), D(f([(242, 112), (256, 112)]), f.w(1.2), 0.3),
        # Übergang und Gefechtskopf
        P(f.r(348, 46, 358, 66, 1), 0.7),
        P(f([(356, 50), (372, 48), (392, 44), (410, 40), (426, 40), (446, 45), (466, 51), (478, 54.5),
             (482, 56), (478, 57.5), (466, 61), (446, 67), (426, 72), (410, 72), (392, 68), (372, 64),
             (356, 62)]), 0.78),
        D(f([(392, 45), (392, 67)]), f.w(1.6), 0.35),
        U(f.e(415, 48, 14, 4), 0.86),
        U(f.e(482, 56, 3, 2.4, n=12), 0.82),
    ]
    return o


def _tank():
    o = [
        # Kettenlauf
        P(rrect(-86, 6, 82, 33, 12.5), 0.5),
    ]
    for x in range(-60, 61, 20):
        o += [P(ell(x, 22, 8.5, 8.5, n=24), 0.62), U(ell(x, 22, 3, 3, n=12), 0.7), D(ell(x, 22, 6, 6, n=24), 0.8, 0.3)]
    o += [P(ell(-76, 17, 7, 7, n=20), 0.6), P(ell(73, 15, 6, 6, n=20), 0.6)]
    for x in range(-80, 80, 7):                                 # Kettenglieder
        o.append(D([(x, 31.2), (x + 3, 31.2)], 1.4, 0.35))
    o += [
        # Wanne mit Schürzen
        P([(-90, 9), (-86, -2), (68, -2), (93, 6), (88, 11), (-88, 11)], 0.66),
        U([(-84, 0), (76, 0), (82, 12), (-84, 12)], 0.7),
        D([(-50, 0), (-50, 12)], 0.9, 0.3), D([(-12, 0), (-12, 12)], 0.9, 0.3), D([(26, 0), (26, 12)], 0.9, 0.3),
        # Turm
        P([(-56, -2), (-54, -10), (-44, -14), (-42, -21), (-28, -24), (24, -24), (42, -15), (46, -2)], 0.76),
        D([(-42, -14), (44, -14)], 0.8, 0.3), U(rect(-56, -12, -44, -4), 0.8),
        R(rrect(-52, -10, -47, -6, 0.8), 0.4),
        U(rrect(36, -19, 50, -7, 1.5), 0.86),                    # Blende
        # Kanone mit Rauchabsauger
        P([(48, -15.2), (106, -14.2), (106, -11.4), (48, -10.4)], 0.82),
        U(rrect(70, -16.6, 82, -9, 2), 0.9),
        U(rrect(104, -15.8, 109, -9.8, 0.8), 0.86),
        # Kommandantenkuppel + MG, Nebelwerfer
        U(rrect(-28, -31, -10, -24, 1.5), 0.86), L([(-20, -33), (4, -33)], 1.5, 0.9),
        U(rrect(10, -28, 18, -24, 1), 0.86),
        L([(28, -22), (34, -26)], 2.0, 0.82), L([(31, -22), (37, -26)], 2.0, 0.82),
    ]
    return o


def _jet():
    o = []
    for sd in (1, -1):
        def m(pts, sd=sd): return [(x * sd, y) for x, y in pts]
        o += [
            P(m([(7, -8), (54, 16), (60, 18), (60, 24), (8, 24)]), 0.56),           # Tragfläche
            L(m([(60, 2), (60, 30)]), 2.4, 0.66),                                   # Rakete
            P(m([(6, 30), (30, 41), (31, 47), (6, 43)]), 0.56),                     # Höhenleitwerk
            D(m([(12, 20), (54, 21)]), 0.8, 0.3),                                   # Klappe
            P(m([(6, -26), (12, -10), (12, 0), (7, 2)]), 0.6),                      # Strake
        ]
    o += [
        P([(0, -58), (3, -50), (5, -38), (7, -22), (8.5, 10), (7.5, 36), (5.5, 44), (-5.5, 44), (-7.5, 36),
           (-8.5, 10), (-7, -22), (-5, -38), (-3, -50)], 0.72),
        U(ell(0, -34, 3.6, 11, n=24), 0.92), R(ell(0, -36, 2, 6, n=16), 0.25),
        P(rrect(-4.5, 42, 4.5, 50, 1.5), 0.68), R(rrect(-3, 45, 3, 50, 1), 0.6),
        U([(0, 10), (1.8, 14), (1.8, 46), (-1.8, 46), (-1.8, 14)], 0.82),          # Seitenleitwerk (Aufsicht)
        D([(-8, -16), (8, -16)], 0.8, 0.3), D([(-8.5, 6), (8.5, 6)], 0.8, 0.3),
    ]
    return o


def _heli():
    return [
        # Heckausleger, Leitwerk, Heckrotor
        P([(-18, -9), (-86, -4), (-86, 1.5), (-18, 5)], 0.6),
        P([(-78, -4), (-91, -27), (-97, -27), (-90, -4), (-86, 1.5)], 0.62),
        L([(-82, 1), (-70, 1)], 2.2, 0.6),
        L([(-98, -40), (-90, -14)], 2.0, 0.78), L([(-106, -24), (-82, -30)], 2.0, 0.78),
        U(ell(-94, -27, 2.6, 2.6, n=12), 0.85),
        # Rumpf
        P([(62, 4), (60, -4), (52, -10), (38, -14), (-4, -15), (-14, -12), (-20, -6), (-22, 6), (-14, 12),
           (46, 12), (58, 9)], 0.68),
        U(rrect(-12, -21.5, 30, -14, 3), 0.8), R(rrect(18, -20, 26, -16, 1), 0.45),
        R([(37, -12.5), (51, -8.5), (57, -2), (37, -2)], 0.65),        # Cockpit
        R(rrect(4, -11, 22, -3, 1.5), 0.6),                             # Kabinenfenster
        D([(0, -13), (0, 10)], 0.9, 0.35), D([(26, -13), (26, 10)], 0.9, 0.35), D([(-14, 3), (54, 3)], 0.8, 0.25),
        # Stummelflügel mit Raketenbehälter
        P(rect(0, 4, 16, 7), 0.72), U(rrect(-2, 7, 18, 12.5, 2.5), 0.8), R(ell(17, 9.75, 0.9, 1.8, n=10), 0.6),
        # Fahrwerk
        L([(34, 10), (32, 20)], 2.2, 0.6), U(ell(31, 21, 5, 5, n=20), 0.7), R(ell(31, 21, 1.8, 1.8, n=10), 0.4),
        L([(-60, -1), (-62, 6)], 1.6, 0.6), U(ell(-62, 7, 2.6, 2.6, n=12), 0.7),
        # Rotormast, Kopf, Blätter
        P(rect(6, -28, 12, -21), 0.78), U(ell(9, -29, 5, 2.8, n=16), 0.9),
        P([(-74, -30), (9, -31), (104, -30.5), (104, -28), (9, -28), (-74, -28)], 0.84),
        D([(-70, -29), (-60, -29)], 0.8, 0.3), D([(94, -29.3), (100, -29.3)], 0.8, 0.3),
    ]


def _parachute():
    top = ell(0, -8, 62, 44, 180, 360, 48)
    rim = []
    for i in range(7):
        x0 = 62 - i * 124 / 7
        rim += ell(x0 - 124 / 14, -8, 124 / 14, 5, 0, 180, 8)
    o = [L([(x, -6), (0, 32)], 1.3, 0.55) for x in (-53, -35, -17.5, 0, 17.5, 35, 53)]
    o += [P(top + rim, 0.66)]
    for x in (-35, -17.5, 0, 17.5, 35):      # Bahnen
        o.append(D([(x * 0.55, -50 + abs(x) * 0.05), (x, -8)], 1.2, 0.4))
    o += [U(ell(-18, -34, 14, 6, n=20), 0.74), U(ell(18, -34, 14, 6, n=20), 0.74)]
    # Springer mit Gurtzeug
    o += [P(ell(0, 33, 5, 5.5, n=20), 0.74), P(rrect(-5.5, 37, 5.5, 50, 3), 0.7),
          L([(-5, 40), (-9, 48)], 2.4, 0.7), L([(5, 40), (9, 48)], 2.4, 0.7),
          L([(-3, 49), (-4, 58)], 2.6, 0.7), L([(3, 49), (4, 58)], 2.6, 0.7),
          D([(-5, 43), (5, 43)], 0.9, 0.35)]
    return o


def _spade():
    return [P(rect(-2.4, -44, 2.4, 26), 0.62), D([(0, -40), (0, 24)], 0.7, 0.25),
            L([(-10, -51), (10, -51)], 3.4, 0.68), L([(-9, -51), (-2.4, -43)], 2.2, 0.66),
            L([(9, -51), (2.4, -43)], 2.2, 0.66),
            P([(-4, 22), (4, 22), (5, 26), (-5, 26)], 0.7),
            P([(-14, 26), (14, 26), (15, 44), (0, 58), (-15, 44)], 0.66),
            R([(-9, 30), (9, 30), (9.5, 42), (0, 51), (-9.5, 42)], 0.18), D([(0, 27), (0, 50)], 1.0, 0.35)]


def _pickaxe():
    return [P(rect(-2.6, -36, 2.6, 56), 0.6), D([(0, -30), (0, 54)], 0.7, 0.25),
            P([(-52, -29), (-26, -42), (0, -46), (26, -42), (52, -29), (26, -36.5), (0, -39), (-26, -36.5)], 0.7),
            U(rrect(-6, -47, 6, -34, 2), 0.8), U(ell(0, -40.5, 2, 2, n=10), 0.9)]


def _engineer():
    return rot_prims(_pickaxe(), -38) + rot_prims(_spade(), 38)


def _signal():
    bolt = [(8, -50), (-20, 4), (-2, 4), (-12, 50), (22, -8), (4, -8), (16, -50)]
    o = []
    for r in (26, 40):
        for a0, a1 in ((205, 245), (-65, -25), (115, 155), (25, 65)):
            o.append(L(ell(0, 0, r, r * 1.05, a0, a1, 12), 5, 0.6))
    o += [P(bolt, 0.8), D([(9, -40), (-12, 2)], 1.0, 0.3), D([(-6, 38), (14, -4)], 1.0, 0.3)]
    return o


def _cannon():
    return [P([(-50, -6.5), (38, -4), (38, -7.5), (50, -7.5), (50, 7.5), (38, 7.5), (38, 4), (-50, 6.5)], 0.68),
            P(ell(-54, 0, 7, 7, n=20), 0.72), U(rect(-32, -9, -26, 9), 0.8), U(rect(-12, -6.5, -8, 6.5), 0.76),
            R(ell(50, 0, 1.4, 4.5, n=12), 0.8), D([(-46, 0), (36, 0)], 0.8, 0.25)]


def _artillery():
    return (rot_prims(_cannon(), -35) + rot_prims(mirror_prims(_cannon()), 35)
            + [P(ell(0, 22, 10, 10, n=24), 0.74), R(ell(0, 22, 5, 5, n=16), 0.3)])


def _binoculars():
    o = []
    for sd in (-1, 1):
        cx = 21 * sd
        o += [P(rrect(cx - 15, -18, cx + 15, 38, 7), 0.66),
              U(rrect(cx - 15, 2, cx + 15, 24, 3), 0.72),
              P(rrect(cx - 9, -32, cx + 9, -16, 3), 0.7),
              R(ell(cx, 32, 11, 4, n=24), 0.55)]
        for y in (5, 9, 13, 17, 21):
            o.append(D([(cx - 14, y), (cx + 14, y)], 0.7, 0.25))
    o += [P(rect(-8, -10, 8, 6), 0.6), U(ell(0, -14, 5, 5, n=16), 0.8), R(ell(0, -14, 2, 2, n=10), 0.4)]
    return o


def _drone():
    o = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 38, sy * 28
            o += [L([(0, 0), (cx, cy)], 6, 0.62), D([(0, 0), (cx, cy)], 1.0, 0.3),
                  L(ell(cx, cy, 19, 19, n=40), 3.2, 0.7),
                  P(ell(cx, cy, 5, 5, n=16), 0.74),
                  L([(cx - 16, cy - 4), (cx + 16, cy + 4)], 2.6, 0.82)]
    o += [P(rrect(-15, -11, 15, 11, 4), 0.74), U(rrect(-10, -7, 10, 4, 2), 0.82),
          R(ell(0, 6, 4.5, 4.5, n=16), 0.6)]
    return o


def _grenade():
    o = [P(ell(0, 8, 23, 29, n=48), 0.68)]
    for y in (-10, 2, 14, 26):
        o.append(D(ell(0, y, 22 * math.sqrt(max(0, 1 - ((y - 8) / 29) ** 2)), 2, 0, 180, 16), 1.6, 0.6))
    for x in (-12, 0, 12):
        o.append(D([(x * 0.85, -19), (x, 8), (x * 0.85, 35)], 1.6, 0.6))
    o += [P(rrect(-9, -31, 9, -18, 2), 0.74),
          U([(7, -30), (14, -28), (30, 10), (25, 12), (11, -20)], 0.84),
          L(ell(-15, -30, 7, 7, n=24), 2.4, 0.82)]
    return o


def _crosshair():
    return [L(ell(0, 0, 40, 40, n=72), 5, 0.68), L(ell(0, 0, 18, 18, n=48), 2.4, 0.62),
            P(rect(-52, -2.4, -9, 2.4), 0.74), P(rect(9, -2.4, 52, 2.4), 0.74),
            P(rect(-2.4, -52, 2.4, -9), 0.74), P(rect(-2.4, 9, 2.4, 52), 0.74),
            U(ell(0, 0, 3.4, 3.4, n=16), 0.86)]


def _knife():
    o = [
        P([(-30, -5.5), (58, -5.5), (74, -4), (98, 0.5), (80, 3), (60, 6), (-30, 6)], 0.68),   # Klinge
        R([(-26, -1.6), (66, -1.6), (66, 0.4), (-26, 0.4)], 0.35),                             # Hohlkehle
        U([(58, -5.5), (74, -4), (98, 0.5), (72, -2.5), (58, -3)], 0.82),                    # Rückenschneide
        P(rrect(-38, -15, -30, 15, 2.5), 0.76),                                               # Parierstange
        P(rrect(-88, -6.5, -38, 6.5, 4), 0.66),                                               # Griff
        U(ell(-91, 0, 6.5, 7.5, n=20), 0.78),                                                 # Knauf
    ]
    for x in range(-82, -40, 6):
        o.append(D([(x, -6), (x + 3, 6)], 1.0, 0.4))
    return o


def _truck():
    o = [
        P(rect(-82, -28, 30, 12), 0.64),
        P([(34, -28), (60, -28), (78, -8), (84, -6), (84, 12), (34, 12)], 0.68),
        R([(42, -22), (58, -22), (70, -8), (42, -8)], 0.6), D([(37, -27), (37, 11)], 0.9, 0.3),
        P(rect(-86, 9, 88, 16), 0.62),
    ]
    for y in range(-24, 10, 6):
        o.append(D([(-80, y), (28, y)], 0.8, 0.25))
    for x in (-58, -31, 62):
        o += [P(ell(x, 20, 12, 12, n=32), 0.62), U(ell(x, 20, 6, 6, n=20), 0.72), R(ell(x, 20, 2, 2, n=10), 0.4)]
    return o


def _anchor():
    return [L(ell(0, -42, 8, 8, n=24), 4, 0.68), P(rect(-3.5, -33, 3.5, 42), 0.68),
            U(rrect(-24, -27, 24, -20, 3), 0.8), U(ell(-24, -23.5, 4, 4, n=12), 0.82), U(ell(24, -23.5, 4, 4, n=12), 0.82),
            L(ell(0, 4, 40, 40, 20, 160, 36), 6, 0.66),
            P([(36, 14), (49, 11), (41, 26)], 0.72), P([(-36, 14), (-49, 11), (-41, 26)], 0.72),
            D([(0, -30), (0, 38)], 0.9, 0.3)]


# ---------------------------------------------------------- Totenköpfe
def _shrink(pts, f, cx, cy):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def _skull():
    """Anatomischer Schädel, frontal: Hirnschädel, Jochbeine, Augenhöhlen, Nase, Zähne, Unterkiefer."""
    o = []
    # Unterkiefer (liegt hinter dem Oberkiefer)
    jaw = mirror_x([(-31, 22), (-31.5, 34), (-29.5, 44), (-24, 50.5), (-14, 55), (0, 56.5)])
    o.append(P(jaw, 0.56))
    o.append(U(ell(0, 51, 11, 4.5, n=24), 0.64))                         # Kinn
    # Hirnschädel + Gesicht bis zur oberen Zahnreihe
    left = ell(0, -20, 40, 40, 270, 165, 30)                             # von oben nach links unten
    left += [(-38, -2), (-40.5, 4), (-41, 10), (-37.5, 15), (-31, 18.5), (-26.5, 23), (-25, 30), (-22.5, 36)]
    face = left + [(-x, y) for x, y in reversed(left)]
    o.append(P(face, 0.62))
    # Wölbung von Stirn und Schädeldach
    for i, (rx, ry, cy) in enumerate(((35, 31, -25), (30, 26, -28), (24, 20, -31), (17, 14, -33))):
        o.append(U(ell(0, cy, rx, ry, n=48), 0.65 + i * 0.035))
    # Schläfengruben
    for sd in (-1, 1):
        o.append(R([(sd * 40, -20), (sd * 34, -15), (sd * 32.5, -5), (sd * 36.5, 1), (sd * 40.5, -6)], 0.3))
    # Jochbeine und Mulde darunter
    for sd in (-1, 1):
        o.append(U(ell(sd * 27.5, 9.5, 9.5, 5.5, n=24), 0.7))
        o.append(R(ell(sd * 19, 21, 6.5, 4.5, n=20), 0.22))
    # Augenbrauenbogen
    for sd in (-1, 1):
        o.append(U([(sd * 3, -14), (sd * 10, -17), (sd * 20, -17.5), (sd * 29, -13), (sd * 31, -8),
                    (sd * 27, -9.5), (sd * 19, -12.5), (sd * 10, -12), (sd * 4, -9)], 0.74))
    # Augenhöhlen: abgestuft tief, unten außen leicht hängend
    for sd in (-1, 1):
        orbit = [(sd * 4, -9), (sd * 10, -13), (sd * 19, -13.5), (sd * 27, -10), (sd * 30, -3), (sd * 28.5, 5),
                 (sd * 23, 9.5), (sd * 15, 10.5), (sd * 8, 8), (sd * 4.5, 3), (sd * 3.5, -3)]
        c = (sd * 16, -1.5)
        o += [R(orbit, 0.5), R(_shrink(orbit, 0.8, *c), 0.75), R(_shrink(orbit, 0.58, *c), 0.95)]
    # Nasenbein und Nasenöffnung
    o.append(U([(-2.5, -11), (2.5, -11), (3.2, 7), (-3.2, 7)], 0.7))
    nose = mirror_x([(0, 8), (-3.5, 10), (-6.5, 16), (-7, 22), (-5, 26), (-1.5, 25.2)])
    o += [R(nose, 0.6), R(_shrink(nose, 0.7, 0, 18), 0.9)]
    o.append(D([(0, 15), (0, 25)], 1.0, 0.3))
    # Mundbereich, Zahnreihen
    o.append(P(rrect(-24, 27.5, 24, 47.5, 7), 0.48))
    for row, (y0, y1) in enumerate(((28.5, 37.2), (38.6, 46.4))):
        for i in range(-4, 4):
            x0 = i * 5.3 + 0.35
            xc = abs(x0 + 2.3)
            dy = (xc / 21) ** 2 * 2.2 * (1 if row == 0 else -1)
            o.append(P(rrect(x0, y0 + dy, x0 + 4.6, y1 + dy, 1.8), 0.74 if row == 0 else 0.7))
    o.append(R(rect(-23, 37.2, 23, 38.6), 0.75))
    # Spalt zwischen Ober- und Unterkiefer an den Seiten
    for sd in (-1, 1):
        o.append(R([(sd * 24.5, 31), (sd * 30.5, 24), (sd * 31.5, 31), (sd * 25.5, 38)], 0.55))
        o.append(D([(sd * 29.5, 39), (sd * 26, 47.5), (sd * 18, 53)], 0.8, 0.25))
    return o


def _bone():
    return [P(rect(-44, -3.4, 44, 3.4), 0.56),
            P(ell(-46, -4.5, 5.5, 5.5, n=20), 0.6), P(ell(-46, 4.5, 5.5, 5.5, n=20), 0.6),
            P(ell(46, -4.5, 5.5, 5.5, n=20), 0.6), P(ell(46, 4.5, 5.5, 5.5, n=20), 0.6),
            D([(-38, 0), (38, 0)], 0.8, 0.2)]


def _skull_bones():
    return (place(_bone(), 1.15, 0, 8, 35, dh=-0.1) + place(_bone(), 1.15, 0, 8, -35, dh=-0.1)
            + place(_skull(), 0.78, 0, -2, dh=0.08))


def _skull_rifles():
    rifle = _plain(_rifle())
    return (place(rifle, 0.9, 0, 6, -33, dh=-0.12) + place(rifle, 0.9, 0, 6, 33, mirror=True, dh=-0.12)
            + place(_skull(), 0.7, 0, -2, dh=0.1))


def _skull_knives():
    k = _knife()
    return (place(k, 1.0, 0, 4, -126, dh=-0.12) + place(k, 1.0, 0, 4, 126, mirror=True, dh=-0.12)
            + place(_skull(), 0.76, 0, -2, dh=0.1))


def _feather(x, y, length, width, ang, h):
    pts = ell(0, 0, length / 2, width / 2, n=28)
    pts = [(px + length / 2, py * (0.55 + 0.45 * (1 - px / length * 0.5 - 0.5))) for px, py in pts]
    pts = rot(pts, ang)
    return [P([(x + px, y + py) for px, py in pts], h),
            D([(x, y)] + [(x + qx, y + qy) for qx, qy in rot([(length * 0.92, 0)], ang)], 0.7, 0.3)]


def _skull_wings():
    wing = []
    # Schwungfedern (lang, außen), Deckfedern (kurz, innen) – fächerförmig nach oben außen
    for i in range(8):
        t = i / 7
        wing += _feather(26 + t * 22, 8 - t * 14, 44 + t * 30, 10, -8 - t * 30, 0.5 + t * 0.02)
    for i in range(6):
        t = i / 5
        wing += _feather(24 + t * 16, 0 - t * 12, 26 + t * 14, 9, -14 - t * 26, 0.62)
    wing.append(P(ell(30, -6, 12, 10, n=24), 0.64))
    o = place(wing, 1.0, 0, 4) + place(wing, 1.0, 0, 4, mirror=True)
    return o + place(_skull(), 0.8, 0, 0, dh=0.1)


WEAPON_SYMBOLS = {
    "Scharfschütze": lambda: _plain(_sniper()),
    "Schütze (Gewehr)": lambda: _plain(_rifle()),
    "MG-Schütze": lambda: _plain(_mg()),
    "Panzerabwehr (RPG)": lambda: _plain(_rpg()),
    "Panzer": _tank,
    "Flugzeug / Jet": _jet,
    "Hubschrauber": _heli,
    "Fallschirmjäger": _parachute,
    "Pionier": _engineer,
    "Fernmelder / Funker": _signal,
    "Artillerie": _artillery,
    "Aufklärung": _binoculars,
    "Drohne": _drone,
    "Granate": _grenade,
    "Fadenkreuz": _crosshair,
    "Kampfmesser": _knife,
    "Logistik / Fahrzeug": _truck,
    "Marine (Anker)": _anchor,
    "Totenkopf": _skull,
    "Totenkopf mit Knochen": _skull_bones,
    "Totenkopf mit Gewehren": _skull_rifles,
    "Totenkopf mit Messern": _skull_knives,
    "Totenkopf mit Schwingen": _skull_wings,
}

# Lang und waagerecht – beim Kreuzen schräg übereinander
_LONG = {"Scharfschütze", "Schütze (Gewehr)", "MG-Schütze", "Panzerabwehr (RPG)", "Kampfmesser"}
# Schon gekreuzt bzw. symmetrisch – „Gekreuzt“ ändert hier nichts
_NO_CROSS = {"Pionier", "Artillerie", "Fadenkreuz", "Drohne", "Totenkopf mit Knochen",
             "Totenkopf mit Gewehren", "Totenkopf mit Messern", "Totenkopf mit Schwingen"}
# Höhere Symbole etwas kleiner skalieren, damit sie ins Band passen
_TALL = {"Totenkopf": 0.82, "Totenkopf mit Knochen": 0.95, "Totenkopf mit Gewehren": 0.95,
         "Totenkopf mit Messern": 0.95, "Totenkopf mit Schwingen": 0.9, "Fallschirmjäger": 0.9,
         "Scharfschütze": 1.3, "Schütze (Gewehr)": 1.2, "MG-Schütze": 1.25, "Panzerabwehr (RPG)": 1.3}


# ------------------------------------------------------------ Prägung
def _mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


_KERNEL = [-1, -1, 0,
           -1, 0, 1,
           0, 1, 1]


def _relief(img, prims, cx, cy, s, colors, k, grad):
    """Höhenkarte bauen, beleuchten und als Metallabzeichen auf img setzen."""
    light, mid, dark, edge = colors
    m = 2                                       # intern doppelt so fein, dann verkleinern
    S = s * m
    xs = [x for p in prims for x, _ in p[1]]
    ys = [y for p in prims for _, y in p[1]]
    pad = 8 * k * m
    ox, oy = min(xs) * S - pad, min(ys) * S - pad
    W = int(max(xs) * S - ox + pad) + 1
    Hh = int(max(ys) * S - oy + pad) + 1

    def tp(pts):
        return [(x * S - ox, y * S - oy) for x, y in pts]

    height = Image.new("L", (W, Hh), 0)
    mask = Image.new("L", (W, Hh), 0)
    sub = Image.new("L", (W, Hh), 0)
    grv = Image.new("L", (W, Hh), 0)
    hd, md, sd, gd = ImageDraw.Draw(height), ImageDraw.Draw(mask), ImageDraw.Draw(sub), ImageDraw.Draw(grv)
    for p in prims:
        pts = tp(p[1])
        if p[0] == "P":
            hd.polygon(pts, fill=int(p[2] * 255))
            md.polygon(pts, fill=255)
            sd.polygon(pts, fill=0)          # verdeckt Vertiefungen darunterliegender Teile
            gd.polygon(pts, fill=0)
        elif p[0] == "L":
            w = max(int(p[2] * S), 1)
            for d, v in ((hd, int(p[3] * 255)), (md, 255), (sd, 0), (gd, 0)):
                d.line(pts, fill=v, width=w, joint="curve")
                r = w / 2
                for x, y in (pts[0], pts[-1]):
                    d.ellipse((x - r, y - r, x + r, y + r), fill=v)
        elif p[0] == "H":
            hd.polygon(pts, fill=0)
            md.polygon(pts, fill=0)
        elif p[0] == "R":
            sd.polygon(pts, fill=int(p[2] * 255))
        elif p[0] == "D":
            gd.line(pts, fill=int(p[3] * 255), width=max(int(p[2] * S), 1), joint="curve")

    unit = S                                     # Pixel pro Einheit
    bevel = max(unit * 1.25, 1.5)
    soft = mask.filter(ImageFilter.GaussianBlur(bevel * 0.6))
    h = ImageChops.multiply(height.filter(ImageFilter.GaussianBlur(bevel * 0.7)), soft)
    # breite Teile leicht gewölbt (wie geprägt)
    dome = mask.filter(ImageFilter.GaussianBlur(unit * 9)).point(lambda v: int(v * 0.6))
    h = ImageChops.add(h.point(lambda v: int(v * 0.75)), ImageChops.multiply(dome, soft))
    sub_b = sub.filter(ImageFilter.GaussianBlur(max(unit * 1.1, 0.8)))
    grv_b = grv.filter(ImageFilter.GaussianBlur(max(unit * 0.4, 0.6)))
    h = ImageChops.subtract(h, ImageChops.lighter(sub_b, grv_b).point(lambda v: int(v * 0.6)))
    sub = ImageChops.lighter(sub, grv)
    h = h.filter(ImageFilter.GaussianBlur(max(unit * 0.35, 0.6)))
    gain = 140.0 / (2 * bevel)                    # typische Steigung an einer Fase
    shade = h.filter(ImageFilter.Kernel((3, 3), _KERNEL, scale=max(4 * gain / 150.0, 0.01), offset=128))

    # Gleicher Metallverlauf wie Kranz und Sterne, Prägung nur als leichte Licht-/Schattenkante
    col = grad.resize((W, Hh), Image.BILINEAR).convert("RGB")
    hl = shade.point(lambda v: min(255, max(0, v - 128) * 1.3))
    dk = shade.point(lambda v: 255 - min(255, max(0, 128 - v) * 1.3))
    ao = sub.filter(ImageFilter.GaussianBlur(max(unit * 0.8, 1))).point(lambda v: 255 - int(v * 0.6))
    col = ImageChops.screen(col, Image.merge("RGB", (hl,) * 3))
    col = ImageChops.multiply(col, Image.merge("RGB", (ImageChops.multiply(dk, ao),) * 3))

    out = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    ow = max(k * 1.1, 1) * m
    sh = mask.filter(ImageFilter.GaussianBlur(ow * 1.6))
    sh = ImageChops.offset(sh, int(ow), int(ow * 1.3)).point(lambda v: int(v * 0.55))
    out.paste((0, 0, 0, 255), (0, 0), sh)
    grown = mask.filter(ImageFilter.GaussianBlur(ow * 0.7)).point(lambda v: 255 if v > 10 else v * 25)
    out.paste(edge + (255,), (0, 0), grown)
    out.paste(col, (0, 0), mask)
    out = out.resize((max(W // m, 1), max(Hh // m, 1)), Image.LANCZOS)
    paste_clipped(img, out, cx + ox / m, cy + oy / m)


def paste_clipped(img, patch, x, y):
    """patch an (x, y) über img legen – auch wenn es teilweise oder ganz außerhalb liegt."""
    x, y = int(x), int(y)
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(patch.width, img.width - x), min(patch.height, img.height - y)
    if right <= left or bottom <= top:
        return
    if (left, top, right, bottom) != (0, 0, patch.width, patch.height):
        patch = patch.crop((left, top, right, bottom))
    img.alpha_composite(patch, (x + left, y + top))


ARRANGEMENTS = ["Einzeln", "Gekreuzt", "Paar nebeneinander"]


def _width(prims):
    xs = [x for p in prims for x, _ in p[1]]
    return max(xs) - min(xs)


def draw_weapon(img, name, cx, cy, size, metal, k, arrangement, metals, gradient, name2=None):
    """Zeichnet ein Symbol als geprägtes Metall. metals = badge_render.METALS.
    arrangement: "Einzeln", "Gekreuzt" oder "Paar nebeneinander" (True/False wie früher erlaubt).
    name2: anderes Symbol für die zweite (linke) Hälfte, sonst dasselbe."""
    if arrangement is True:
        arrangement = "Gekreuzt"
    elif not arrangement:
        arrangement = "Einzeln"
    prims = WEAPON_SYMBOLS[name]()
    prims2 = WEAPON_SYMBOLS[name2]() if name2 in WEAPON_SYMBOLS and name2 != name else prims
    other = prims2 is not prims
    s = 0.72 * k * size * _TALL.get(name, 1.0)
    long1 = name in _LONG
    long2 = (name2 in _LONG) if other else long1
    if arrangement == "Gekreuzt" and (other or name not in _NO_CROSS):
        if long1 or long2 or other:          # schräg über Kreuz, Mündungen nach oben
            prims = (place(prims2, 0.85, 0, 0, 32, mirror=True, dh=-0.1)
                     + place(prims, 0.85, 0, 0, -32))
        else:                                # kompakte Symbole: als Paar wie bisher
            arrangement = "Paar nebeneinander"
    if arrangement == "Paar nebeneinander" and (other or name not in _NO_CROSS):
        half = max(_width(prims), _width(prims2)) / 2 * 1.06 + 6     # mit etwas Abstand
        f = min(0.8, 150 / (2 * half)) if (long1 or long2) else min(0.72, 120 / (2 * half))
        tilt = -12 if long1 else 10          # Waffen: Mündungen leicht nach oben außen
        tilt2 = -12 if long2 else 10
        prims = place(prims2, f, -half * f, 0, -tilt2, mirror=True) + place(prims, f, half * f, 0, tilt)
    _relief(img, prims, cx, cy, s, metals[metal], k, gradient(metal))
