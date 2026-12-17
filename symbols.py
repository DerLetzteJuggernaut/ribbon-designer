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

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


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
def _sniper():
    o = [
        # Schaft mit Daumenloch und Wangenauflage (Präzisionsschaft)
        P([(-101, -8), (-98, -10), (-62, -10), (-56, -6), (-50, -5), (-50, 8), (-58, 8), (-66, 9),
           (-74, 12), (-86, 18), (-96, 22), (-101, 22)]),
        H([(-78, -3), (-62, -3), (-58, 2), (-62, 6), (-70, 8), (-80, 11)]),
        U([(-93, -10), (-64, -10), (-61, -7.5), (-93, -7.5)], 0.72),
        D([(-97, -9), (-97, 21)], 1.6), U(rect(-101, -8, -98, 22), 0.7),
        U(rrect(-92, 2, -84, 7, 1.5), 0.7),
        # Griff, Abzug
        P([(-48, 6), (-38, 6), (-30, 25), (-33, 28), (-41, 28), (-45, 18)], 0.62),
        D([(-42, 14), (-36, 13)], 1.0, 0.35), D([(-40, 19), (-34, 18)], 1.0, 0.35), D([(-38, 24), (-33, 23)], 1.0, 0.35),
        L([(-38, 7), (-35, 14), (-25, 15), (-21, 7)], 2.0, 0.55), L([(-30, 8), (-29, 12)], 1.4, 0.5),
        # Gehäuse, Kammerstängel
        P(rrect(-52, -6, 6, 7, 1.5), 0.62),
        R(rrect(-30, -4.5, -15, -0.5, 0.8), 0.6),
        L([(-15, -1), (-10, 10)], 2.6, 0.75), U(ell(-9.5, 11.5, 3.4, 3.4, n=16), 0.85),
        # Magazin
        P([(-14, 6), (-2, 6), (-1, 19), (-14, 19)], 0.58), D([(-13, 12), (-2, 12)], 1.0, 0.35),
        # Vorderschaft (Schiene mit Schlitzen)
        P(rrect(4, -7, 50, 6, 1.5), 0.6),
    ] + slots(9, 46, -3, 2, 7.5, 4.5) + [
        # Lauf (konisch), Mündungsbremse
        P([(48, -3.2), (92, -2.3), (92, 2.1), (48, 3.0)], 0.66),
        P(rrect(90, -4.6, 104, 4.0, 1), 0.7),
        R(rrect(93, -3.2, 96, 2.6, 0.8), 0.7), R(rrect(98.5, -3.2, 101.5, 2.6, 0.8), 0.7),
        # Montageschiene, Ringe, Zielfernrohr
        P(rect(-36, -9, 10, -6), 0.62), D([(-34, -7.5), (8, -7.5)], 0.8, 0.3),
        P(rrect(-28, -22, -21, -6, 1), 0.66), P(rrect(-1, -22, 6, -6, 1), 0.66),
        P(rect(-34, -19.8, 9, -14.2), 0.82),
        P([(-34, -20.8), (-40, -22.2), (-48, -22.6), (-48, -11.4), (-40, -11.8), (-34, -13.2)], 0.82),
        P([(9, -20.2), (15, -23.4), (31, -23.8), (31, -10.2), (15, -10.6), (9, -13.8)], 0.82),
        U(rrect(-18, -27, -8, -19.5, 1.5), 0.9), D([(-17, -24.5), (-9, -24.5)], 0.8, 0.4),
        U(ell(-13, -17, 3.2, 3.2, n=16), 0.95),
        D([(-47, -20.5), (-47, -13.5)], 1.0, 0.4), D([(30, -22), (30, -12)], 1.2, 0.4),
        # Zweibein
        P(rrect(40, 4, 50, 9, 1), 0.6),
        L([(43, 7), (34, 36)], 3.0, 0.62), L([(47, 7), (57, 36)], 3.0, 0.5),
        D([(36.5, 28), (38.5, 22)], 0.9, 0.35), D([(54, 28), (52, 22)], 0.9, 0.35),
        U(rrect(31, 35, 38, 38, 1), 0.62), U(rrect(54, 35, 61, 38, 1), 0.55),
    ]
    return o


def _rifle():
    return [
        # Schulterstütze (ausziehbar) + Puffertubus
        P(rect(-76, -4, -54, 3), 0.55),
        P([(-101, -10), (-80, -10), (-74, -5), (-74, 7), (-82, 8), (-96, 15), (-101, 16)], 0.64),
        R(rrect(-94, -6, -82, -1, 1.5), 0.5), D([(-98, -9), (-98, 15)], 1.4, 0.4),
        D([(-72, -4), (-72, 3)], 1.0, 0.35), D([(-64, -4), (-64, 3)], 1.0, 0.35),
        # Griff, Abzugsbügel
        P([(-62, 6), (-52, 6), (-44, 26), (-46, 28.5), (-55, 28.5), (-58, 18)], 0.62),
        D([(-56, 14), (-50, 13)], 1.0, 0.35), D([(-54, 20), (-48, 19)], 1.0, 0.35),
        L([(-52, 8), (-49, 13), (-40, 13.5), (-37, 8)], 2.0, 0.55), L([(-45, 8), (-44, 12)], 1.4, 0.5),
        # Magazin (gebogen, gerippt)
        P([(-39, 7), (-25, 7), (-22, 19), (-18, 33), (-32, 36), (-36, 22)], 0.6),
        D([(-36, 14), (-24, 14)], 1.0, 0.35), D([(-34, 22), (-21, 21)], 1.0, 0.35), D([(-32, 29), (-19.5, 27.5)], 1.0, 0.35),
        # Unterteil mit Magazinschacht
        P([(-58, -1), (-6, -1), (-6, 6), (-20, 6), (-22, 9), (-42, 9), (-46, 6), (-58, 6)], 0.64),
        D([(-58, 2.5), (-6, 2.5)], 0.8, 0.25),
        # Oberteil, Auswurf, Durchladehebel
        P(rect(-58, -8, 4, -1), 0.68),
        R(rrect(-36, -6.5, -24, -3, 0.8), 0.65), U(ell(-20, -1.5, 2.6, 2.6, n=14), 0.8),
        # Schiene oben
        P(rect(-58, -12, 42, -8), 0.7),
    ] + slots(-56, 40, -11.5, -9, 3.2, 1.6, 0.4) + [
        U(rrect(-52, -17, -44, -12, 1), 0.82),
        # Handschutz mit Schlitzen
        P(rrect(4, -8, 46, 5, 2), 0.64),
    ] + slots(9, 42, -4, 1.5, 6.5, 4) + [
        # Lauf, Mündungsfeuerdämpfer
        P(rect(46, -2.2, 80, 1.8), 0.66),
        P(rrect(78, -3.8, 94, 3.2, 1), 0.7),
        R(rrect(81, -2.8, 84, 2.2, 0.8), 0.6), R(rrect(86.5, -2.8, 89.5, 2.2, 0.8), 0.6),
        # Korn
        U([(36, -12), (37.5, -19), (41, -19), (42, -12)], 0.8),
    ]


def _mg():
    o = [
        P([(-101, -8), (-72, -6), (-66, -3), (-66, 9), (-74, 10), (-101, 17)], 0.64),
        H([(-92, -3), (-76, -2.5), (-72, 0), (-72, 5), (-92, 9)]),
        U(rect(-101, -8, -97, 17), 0.72),
        P([(-58, 7), (-48, 7), (-40, 26), (-42, 28.5), (-51, 28.5), (-54, 18)], 0.62),
        L([(-48, 9), (-45, 14), (-36, 14.5), (-33, 9)], 2.0, 0.55),
        # Gehäuse, Zuführdeckel
        P(rrect(-68, -9, 14, 9, 1.5), 0.64),
        U([(-42, -9), (-38, -15), (4, -15), (8, -9)], 0.76), D([(-36, -12), (2, -12)], 0.9, 0.3),
        U(rrect(-62, -15, -54, -9, 1), 0.78),
        # Munitionskasten + Gurt
        P(rrect(-32, 9, -8, 28, 2), 0.6), D([(-32, 13), (-8, 13)], 1.2, 0.45),
        U(rrect(-23, 17, -17, 22, 1), 0.7), D([(-29, 24), (-11, 24)], 0.8, 0.3),
    ]
    for i in range(5):                                      # Gurtglieder zwischen Kasten und Waffe
        x = -4 + i * 3.6
        o.append(U(rot(rrect(x - 1.4, 5 + i * 0.3, x + 1.4, 13 + i * 0.6, 0.6), -12, x, 9), 0.72))
    o += [
        # Laufmantel mit Kühllöchern
        P(rrect(14, -6.5, 72, 4.5, 2), 0.66),
    ]
    for i in range(6):
        o.append(R(ell(20 + i * 9, -1, 2.8, 2.4, n=14), 0.7))
    o += [
        P(rect(72, -2, 94, 1.6), 0.68), P(rrect(92, -3.8, 105, 3.4, 1), 0.72),
        R(rrect(95, -2.6, 98, 2.2, 0.8), 0.6), R(rrect(100, -2.6, 103, 2.2, 0.8), 0.6),
        # Tragegriff
        L([(20, -6), (25, -17), (44, -17), (48, -6)], 2.8, 0.78),
        # Zweibein
        P(rrect(62, 3, 72, 8, 1), 0.6),
        L([(65, 6), (56, 36)], 3.0, 0.62), L([(69, 6), (80, 36)], 3.0, 0.5),
        U(rrect(53, 35, 60, 38, 1), 0.62), U(rrect(77, 35, 84, 38, 1), 0.55),
    ]
    return o


def _rpg():
    return [
        P(rect(-80, -4.2, 48, 4.2), 0.62),
        P([(-80, -4.2), (-88, -6), (-101, -11.5), (-101, 11.5), (-88, 6), (-80, 4.2)], 0.66),
        R(ell(-100, 0, 1.6, 9, n=16), 0.6),
        # Hitzeschutz aus Holz
        U(rrect(-36, -6.8, 12, 6.8, 2), 0.74),
        D([(-33, -3), (9, -3.5)], 0.8, 0.3), D([(-33, 1), (9, 0.6)], 0.8, 0.3), D([(-33, 4.2), (9, 4)], 0.8, 0.3),
        # Griffe
        P([(-50, 4), (-42, 4), (-38, 23), (-40, 25.5), (-47, 25.5), (-49, 16)], 0.62),
        P([(-14, 6), (-6, 6), (-3, 23), (-5, 25.5), (-12, 25.5), (-13, 16)], 0.62),
        L([(-42, 6), (-39, 11), (-31, 11), (-28, 5)], 1.8, 0.55),
        # Optik
        U(rrect(-28, -15.5, -10, -8, 1.5), 0.86), U(rect(-33, -14.5, -28, -9), 0.86),
        R(ell(-10.5, -11.75, 1.4, 3, n=12), 0.6),
        P(rect(-24, -8, -20, -4), 0.66),
        # Gefechtskopf
        P(rect(46, -3, 56, 3), 0.62), D([(48, -3), (48, 3)], 0.8, 0.4), D([(52, -3), (52, 3)], 0.8, 0.4),
        P([(54, -3), (58, -6.5), (66, -11.5), (72, -12.5), (84, -12.5), (98, -5.5), (106, -1.8), (111, -1.6),
           (111, 1.6), (106, 1.8), (98, 5.5), (84, 12.5), (72, 12.5), (66, 11.5), (58, 6.5), (54, 3)], 0.76),
        D([(72, -12), (72, 12)], 1.0, 0.4), D([(84, -12), (84, 12)], 1.0, 0.4),
        U(ell(76, -6, 5, 2.5, n=16), 0.86),
    ]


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
    rifle = _rifle()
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
    "Scharfschütze": _sniper,
    "Schütze (Gewehr)": _rifle,
    "MG-Schütze": _mg,
    "Panzerabwehr (RPG)": _rpg,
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
         "Totenkopf mit Messern": 0.95, "Totenkopf mit Schwingen": 0.9, "Fallschirmjäger": 0.9}


# ------------------------------------------------------------ Prägung
def _mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


_KERNEL = [-1, -1, 0,
           -1, 0, 1,
           0, 1, 1]


def _relief(img, prims, cx, cy, s, colors, k):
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

    # Metallfarbe aus der Beleuchtung: mehrstufig wie poliertes Metall
    white = tuple(min(255, int(c + (255 - c) * 0.85)) for c in light)
    stops = [(0, tuple(int(c * 0.35) for c in dark)), (70, tuple(int(c * 0.75) for c in dark)),
             (110, _mix(dark, mid, 0.6)), (140, mid), (175, _mix(mid, light, 0.75)),
             (205, light), (240, white), (255, white)]
    lut = []
    for ch in range(3):
        for v in range(256):
            for (a, ca), (b, cb) in zip(stops, stops[1:]):
                if a <= v <= b:
                    t = (v - a) / max(b - a, 1)
                    lut.append(int(ca[ch] + (cb[ch] - ca[ch]) * t))
                    break
    col = Image.merge("RGB", (shade,) * 3).point(lut)
    # Weicher Verlauf (oben heller) und Abdunklung in Vertiefungen
    grad = Image.linear_gradient("L").resize((W, Hh)).point(lambda v: 255 - int(v * 0.3))
    ao = sub.filter(ImageFilter.GaussianBlur(max(unit * 0.8, 1))).point(lambda v: 255 - int(v * 0.8))
    shade_mul = ImageChops.multiply(grad, ao)
    col = ImageChops.multiply(col, Image.merge("RGB", (shade_mul,) * 3))
    # Spiegelung der Umgebung: schräge helle und dunkle Bänder wie auf poliertem Metall
    diag = Image.linear_gradient("L").rotate(-35, resample=Image.BILINEAR, expand=True)
    diag = diag.crop(((diag.width - 182) // 2, (diag.height - 182) // 2,
                      (diag.width + 182) // 2, (diag.height + 182) // 2)).resize((W, Hh), Image.BILINEAR)
    wave = [int(128 + 127 * math.sin(v / 255 * math.pi * 2.6 + 0.6)) for v in range(256)]
    band = diag.point(wave)
    hl = band.point(lambda v: max(0, v - 150) * 1.1).filter(ImageFilter.GaussianBlur(2))
    dk = band.point(lambda v: 255 - max(0, 110 - v) * 0.7)
    col = ImageChops.screen(col, Image.merge("RGB", (hl,) * 3))
    col = ImageChops.multiply(col, Image.merge("RGB", (dk,) * 3))

    out = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    ow = max(k * m * 0.9, 1)
    sh = mask.filter(ImageFilter.GaussianBlur(ow * 1.8))
    sh = ImageChops.offset(sh, int(ow * 1.2), int(ow * 1.6)).point(lambda v: int(v * 0.6))
    out.paste((0, 0, 0, 255), (0, 0), sh)
    grown = mask.filter(ImageFilter.GaussianBlur(ow * 0.35)).point(lambda v: min(170, v * 6))
    out.paste(edge + (255,), (0, 0), grown)
    out.paste(col, (0, 0), mask)
    out = out.resize((max(W // m, 1), max(Hh // m, 1)), Image.LANCZOS)
    x0, y0 = int(cx + ox / m), int(cy + oy / m)
    cxp, cyp = max(0, -x0), max(0, -y0)
    if cxp or cyp:
        out = out.crop((cxp, cyp, out.width, out.height))
    img.alpha_composite(out, (max(x0, 0), max(y0, 0)))


def draw_weapon(img, name, cx, cy, size, metal, k, crossed, metals):
    """Zeichnet ein Symbol als geprägtes Metall. metals = badge_render.METALS."""
    prims = WEAPON_SYMBOLS[name]()
    s = 0.72 * k * size * _TALL.get(name, 1.0)
    if crossed and name in _LONG:          # gekreuzt, Mündungen nach oben
        prims = place(prims, 0.85, 0, 0, 32, mirror=True, dh=-0.1) + place(prims, 0.85, 0, 0, -32)
    elif crossed and name not in _NO_CROSS:  # kompakte Symbole: als Paar nebeneinander
        xs = [x for p in prims for x, _ in p[1]]
        half = (max(xs) - min(xs)) / 2 * 0.98 + 4
        f = min(0.72, 120 / (2 * half))
        prims = place(prims, f, -half * f, 0, -10, mirror=True) + place(prims, f, half * f, 0, 10)
    _relief(img, prims, cx, cy, s, metals[metal], k)
