"""Symbole für Waffengattungen als Vektor-Silhouetten (eigene, schlichte Zeichnungen).

Jedes Symbol ist eine Liste einfacher Grundformen in einem Einheitsraster
(Mitte = 0/0, Gewehre ca. 200 breit, kompakte Symbole ca. 100 hoch).
Gezeichnet wird es als eine Metallform (Gold/Silber/Bronze/Weiß) mit Kontur und Schatten.

Grundformen:
  ("P", punkte)            gefülltes Polygon
  ("H", punkte)            Loch (radiert aus der Form)
  ("L", punkte, breite)    dicke Linie
  ("D", punkte, breite)    Detail-Linie (dunkle Gravur, nur innerhalb der Form)
  ("DP", punkte)           Detail-Fläche (Schattierung)
"""
import math


# ---------------------------------------------------------------- Helfer
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ell(cx, cy, rx, ry, a0=0, a1=360, n=40):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rrect(x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    pts = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += ell(cx, cy, r, r, a, a + 90, 8)
    return pts


def rot(pts, ang, cx=0, cy=0):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def P(p): return ("P", p)
def H(p): return ("H", p)
def L(p, w): return ("L", p, w)
def D(p, w=1.6): return ("D", p, w)
def DP(p): return ("DP", p)


# --------------------------------------------------------------- Symbole
def _sniper():
    return [
        P([(-100, -6), (-56, -6), (-48, 0), (-48, 8), (-62, 8), (-74, 5), (-100, 22)]),   # Schaft
        P(rect(-50, -6, 12, 6)),                                                        # Gehäuse
        P(rect(10, -3, 94, 1.5)), P(rect(90, -5.5, 102, 4)),                            # Lauf, Mündungsbremse
        P(rrect(-38, -21, 12, -13, 4)),                                                 # Zielfernrohr
        P([(12, -22), (24, -25), (24, -9), (12, -12)]),
        P([(-38, -22), (-47, -24), (-47, -10), (-38, -12)]),
        P(rect(-28, -14, -23, -5)), P(rect(-2, -14, 3, -5)),                            # Montagen
        P([(-36, 5), (-27, 5), (-21, 24), (-30, 25)]),                                  # Griff
        L([(-22, 6), (-20, 14), (-11, 14), (-9, 6)], 2.4),                              # Abzugsbügel
        P(rect(-6, 5, 6, 17)),                                                          # Magazin
        L([(42, 1), (32, 34)], 3.2), L([(42, 1), (54, 34)], 3.2),                       # Zweibein
        D([(-100, 8), (-60, 2)]), D([(-34, -17), (8, -17)], 1.2),
    ]


def _rifle():
    return [
        P([(-100, -9), (-62, -5), (-62, 8), (-100, 19)]),                               # Schaft
        P(rect(-64, -8, 12, 6)),                                                        # Gehäuse
        P(rect(-54, -14, -2, -8)),                                                      # Schiene
        P(rrect(10, -7, 60, 5, 2)),                                                     # Handschutz
        P(rect(58, -2.5, 96, 1.5)), P(rect(92, -4.5, 100, 3.5)),                        # Lauf
        P([(46, -7), (50, -18), (55, -18), (56, -7)]),                                  # Korn
        P([(-24, 5), (-9, 5), (-1, 36), (-16, 39)]),                                    # Magazin (gebogen)
        P([(-50, 5), (-40, 5), (-35, 26), (-45, 27)]),                                  # Griff
        L([(-40, 6), (-36, 13), (-28, 13), (-26, 6)], 2.2),
        D([(16, -1), (54, -1)], 1.4), D([(-20, 14), (-8, 12)], 1.2),
    ]


def _mg():
    holes = []
    for i in range(5):
        x = 24 + i * 11
        holes.append(D(ell(x, -1, 3, 2.2, n=12), 1.4))
    return [
        P([(-100, -8), (-60, -6), (-60, 9), (-100, 16)]),
        P(rect(-62, -10, 18, 8)),
        P(rect(-52, -15, 10, -10)),                                                     # Deckel
        P(rrect(16, -7, 82, 5, 3)),                                                     # Mantel
        P(rect(80, -2.5, 100, 1.5)), P(rect(96, -5, 104, 4)),
        P(rrect(-30, 8, -2, 30, 2)),                                                    # Gurtkasten
        P([(-50, 8), (-40, 8), (-36, 26), (-46, 27)]),
        L([(-2, -12), (8, -24), (22, -24), (30, -12)], 3),                              # Tragegriff
        L([(70, 4), (58, 36)], 3.2), L([(70, 4), (84, 36)], 3.2),
        D([(-26, 15), (-6, 15)], 1.2), D([(-26, 22), (-6, 22)], 1.2),
    ] + holes


def _rpg():
    return [
        P(rect(-88, -5, 60, 5)),                                                        # Rohr
        P([(-88, -5), (-102, -11), (-102, 11), (-88, 5)]),                              # Trichter
        P([(58, -4), (68, -14), (92, -13), (110, 0), (92, 13), (68, 14), (58, 4)]),     # Gefechtskopf
        P([(-32, 4), (-23, 4), (-18, 24), (-27, 25)]),                                  # Griffe
        P([(8, 4), (17, 4), (20, 22), (11, 22)]),
        P(rect(-12, -15, 0, -4)), P(rect(-10, -19, -2, -15)),                           # Visier
        D([(68, -13), (68, 13)], 1.4), D([(80, -13), (80, 13)], 1.2),
        D([(-84, 0), (56, 0)], 1.0),
    ]


def _tank():
    wheels = [D(ell(x, 22, 7.5, 7.5, n=18), 1.6) for x in (-58, -36, -14, 8, 30, 52)]
    return [
        P(rrect(-84, 10, 84, 34, 12)),                                                  # Kette
        P([(-86, 12), (-78, 0), (72, 0), (90, 12)]),                                    # Wanne
        P([(-42, 1), (-36, -18), (24, -19), (38, 1)]),                                  # Turm
        P(rect(30, -13, 100, -7.5)), P(rect(96, -15.5, 106, -5)),                       # Kanone
        P(rrect(-24, -25, -6, -17, 2)),                                                 # Kuppel
        D([(-84, 12), (88, 12)], 1.4), D([(-30, -10), (20, -10)], 1.0),
    ] + wheels


def _jet():
    return [
        P([(0, -52), (6, -38), (7, 30), (4, 44), (-4, 44), (-7, 30), (-6, -38)]),        # Rumpf
        P([(-6, -6), (-64, 18), (-64, 26), (-6, 14), (6, 14), (64, 26), (64, 18), (6, -6)]),
        P([(-5, 28), (-26, 42), (-26, 48), (-4, 43), (4, 43), (26, 48), (26, 42), (5, 28)]),
        P([(-6, -26), (-20, -18), (-20, -15), (-6, -18)]), P([(6, -26), (20, -18), (20, -15), (6, -18)]),
        DP([(0, -46), (3.5, -36), (0, -26), (-3.5, -36)]),                              # Kanzel
        D([(0, -22), (0, 40)], 1.0),
    ]


def _heli():
    return [
        P(ell(20, 0, 30, 15)),                                                          # Kabine
        P([(-4, -7), (-80, -2), (-80, 3), (-4, 10)]),                                   # Heckausleger
        P([(-80, -1), (-92, -20), (-85, -20), (-72, -1)]),                              # Seitenleitwerk
        L([(-87, -22), (-87, 0)], 2.5), L([(-95, -11), (-79, -11)], 2.5),               # Heckrotor
        P(rect(15, -22, 21, -13)),                                                      # Mast
        P(rrect(-62, -27, 100, -22, 2)),                                                # Hauptrotor
        L([(-6, 27), (52, 27), (60, 20)], 3), L([(6, 13), (4, 27)], 2.6), L([(38, 13), (40, 27)], 2.6),
        DP([(30, -12), (46, -6), (49, 2), (30, 2)]),                                    # Cockpitscheibe
        D([(-10, 0), (8, -12)], 1.0),
    ]


def _parachute():
    top = ell(0, -8, 62, 44, 180, 360, 40)
    rim = []
    for i in range(6):                                  # gewellter Saum
        x0 = 62 - i * 124 / 6
        rim += ell(x0 - 124 / 12, -8, 124 / 12, 6, 0, 180, 8)
    lines = [L([(x, -6), (0, 34)], 1.6) for x in (-56, -34, -12, 12, 34, 56)]
    return [P(top + rim)] + lines + [
        P(ell(0, 34, 5.5, 5.5)), P(rrect(-5, 38, 5, 52, 3)),                            # Springer
        D([(-21, -50), (-12, -2)], 1.4), D([(21, -50), (12, -2)], 1.4), D([(0, -52), (0, -2)], 1.4),
    ]


def _spade():
    return ([P(rect(-2.5, -46, 2.5, 28)), L([(-11, -50), (11, -50)], 4),
             P([(-14, 26), (14, 26), (14, 42), (0, 56), (-14, 42)]), D([(0, 28), (0, 48)], 1.2)])


def _pickaxe():
    return ([P(rect(-2.5, -36, 2.5, 56)),
             P([(-50, -30), (-24, -44), (0, -48), (24, -44), (50, -30), (24, -38), (0, -40), (-24, -38)]),
             P(rrect(-6, -46, 6, -34, 2))])


def _engineer():
    out = []
    for prim in _pickaxe():
        out.append(_rot_prim(prim, -38))
    for prim in _spade():
        out.append(_rot_prim(prim, 38))
    return out


def _signal():
    bolt = [(8, -50), (-20, 4), (-2, 4), (-12, 50), (22, -8), (4, -8), (16, -50)]
    out = [P(bolt)]
    for r in (26, 40):
        out.append(L(ell(0, 0, r, r * 1.05, 205, 245, 10), 5))
        out.append(L(ell(0, 0, r, r * 1.05, -65, -25, 10), 5))
        out.append(L(ell(0, 0, r, r * 1.05, 115, 155, 10), 5))
        out.append(L(ell(0, 0, r, r * 1.05, 25, 65, 10), 5))
    return out


def _cannon():
    return [P([(-50, -6.5), (38, -4), (38, -7.5), (50, -7.5), (50, 7.5), (38, 7.5), (38, 4), (-50, 6.5)]),
            P(ell(-54, 0, 7, 7)), P(rect(-32, -9, -26, 9)),
            D([(-46, 0), (36, 0)], 1.0)]


def _artillery():
    out = [_rot_prim(p, -35) for p in _cannon()]
    out += [_rot_prim(_mirror_prim(p), 35) for p in _cannon()]
    out.append(P(ell(0, 22, 10, 10)))
    return out


def _binoculars():
    return [
        P(rrect(-36, -18, -6, 38, 7)), P(rrect(6, -18, 36, 38, 7)),
        P(rect(-8, -8, 8, 6)), P(rrect(-30, -32, -12, -16, 3)), P(rrect(12, -32, 30, -16, 3)),
        D(ell(-21, 30, 10, 4, n=24), 1.4), D(ell(21, 30, 10, 4, n=24), 1.4),
        D([(-36, 8), (-6, 8)], 1.4), D([(6, 8), (36, 8)], 1.4),
    ]


def _drone():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(L([(0, 0), (sx * 38, sy * 28)], 6))
            out.append(L(ell(sx * 38, sy * 28, 19, 19, n=36), 3.4))
            out.append(P(ell(sx * 38, sy * 28, 4.5, 4.5)))
            out.append(D([(sx * 38 - 15, sy * 28 - 3), (sx * 38 + 15, sy * 28 + 3)], 1.4))
    out.append(P(rrect(-15, -11, 15, 11, 4)))
    out.append(DP(ell(0, 3, 4.5, 4.5)))
    return out


def _grenade():
    det = [D([(-22, y), (22, y)], 1.4) for y in (-4, 8, 20)]
    det += [D([(x, -18), (x, 34)], 1.4) for x in (-10, 0, 10)]
    return [
        P(ell(0, 8, 23, 29)), P(rrect(-9, -30, 9, -18, 2)),
        P([(7, -30), (14, -28), (30, 10), (25, 12), (11, -20)]),                        # Bügel
        L(ell(-15, -30, 7, 7, n=24), 2.6),                                              # Ring
    ] + det


def _crosshair():
    return [
        L(ell(0, 0, 40, 40, n=60), 5), L(ell(0, 0, 18, 18, n=40), 2.4),
        P(rect(-52, -2.5, -10, 2.5)), P(rect(10, -2.5, 52, 2.5)),
        P(rect(-2.5, -52, 2.5, -10)), P(rect(-2.5, 10, 2.5, 52)),
        P(ell(0, 0, 3.5, 3.5)),
    ]


def _knife():
    return [
        P([(-30, -5), (70, -5), (96, 0), (70, 6), (-30, 6)]),                           # Klinge
        P(rrect(-38, -14, -30, 14, 2)),                                                 # Parierstange
        P(rrect(-86, -6, -38, 6, 4)), P(ell(-88, 0, 6, 7)),                             # Griff, Knauf
        D([(-28, 0), (80, 0)], 1.2),
        D([(-76, -6), (-76, 6)], 1.2), D([(-64, -6), (-64, 6)], 1.2), D([(-52, -6), (-52, 6)], 1.2),
    ]


def _truck():
    return [
        P(rect(-80, -26, 30, 12)),                                                      # Pritsche
        P([(34, -26), (62, -26), (80, -6), (82, 12), (34, 12)]),                        # Fahrerhaus
        P(rect(-84, 10, 86, 16)),
        P(ell(-56, 20, 12, 12)), P(ell(-28, 20, 12, 12)), P(ell(60, 20, 12, 12)),
        DP([(42, -20), (60, -20), (72, -6), (42, -6)]),
        D(ell(-56, 20, 5, 5, n=16), 1.4), D(ell(-28, 20, 5, 5, n=16), 1.4), D(ell(60, 20, 5, 5, n=16), 1.4),
        D([(-80, -14), (30, -14)], 1.0), D([(-80, -2), (30, -2)], 1.0),
    ]


def _anchor():
    return [
        L(ell(0, -40, 9, 9, n=24), 4.5), P(rect(-3.5, -31, 3.5, 40)),
        P(rrect(-24, -24, 24, -17, 3)),
        L(ell(0, 6, 40, 40, 20, 160, 30), 6),
        P([(36, 16), (48, 14), (40, 26)]), P([(-36, 16), (-48, 14), (-40, 26)]),
    ]


def _rot_prim(prim, ang):
    return (prim[0], rot(prim[1], ang)) + tuple(prim[2:])


def _mirror_prim(prim):
    return (prim[0], [(-x, y) for x, y in prim[1]]) + tuple(prim[2:])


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
}

# Symbole, die von sich aus waagerecht liegen (Gewehre usw.) – beim Kreuzen schräg stellen
_LONG = {"Scharfschütze", "Schütze (Gewehr)", "MG-Schütze", "Panzerabwehr (RPG)", "Kampfmesser"}
# Schon von sich aus gekreuzt bzw. symmetrisch – „Gekreuzt“ ändert hier nichts
_NO_CROSS = {"Pionier", "Artillerie", "Fadenkreuz", "Drohne"}


def draw_weapon(img, name, cx, cy, size, metal, k, crossed, metal_shape):
    """Zeichnet ein Waffengattungs-Symbol. metal_shape = badge_render._metal_shape."""
    prims = WEAPON_SYMBOLS[name]()
    s = 0.72 * k * size
    if crossed and name in _LONG:          # gekreuzt, Mündungen nach oben
        copies = [[_rot_prim(_mirror_prim(p), 32) for p in prims],
                  [_rot_prim(p, -32) for p in prims]]
        s *= 0.85
        offs = [(0, 0), (0, 0)]
    elif crossed and name not in _NO_CROSS:  # kompakte Symbole: als Paar nebeneinander
        copies = [[_rot_prim(_mirror_prim(p), -10) for p in prims],
                  [_rot_prim(p, 10) for p in prims]]
        xs = [x for p in prims for x, _ in p[1]]
        half = (max(xs) - min(xs)) / 2 * 0.98 + 4
        s *= min(0.72, 120 / (2 * half))
        offs = [(-half, 0), (half, 0)]
    else:
        copies, offs = [prims], [(0, 0)]

    for prims_c, (ox_u, oy_u) in zip(copies, offs):
        def tf(pts, ox_u=ox_u, oy_u=oy_u):
            return [(cx + (x + ox_u) * s, cy + (y + oy_u) * s) for x, y in pts]

        allp = [pt for p in prims_c for pt in tf(p[1])]
        bbox = (min(p[0] for p in allp) - 4 * k, min(p[1] for p in allp) - 4 * k,
                max(p[0] for p in allp) + 4 * k, max(p[1] for p in allp) + 4 * k)

        def shape(d, ox, oy, prims_c=prims_c, tf=tf):
            for p in prims_c:
                pts = [(x + ox, y + oy) for x, y in tf(p[1])]
                if p[0] == "P":
                    d.polygon(pts, fill=255)
                elif p[0] == "H":
                    d.polygon(pts, fill=0)
                elif p[0] == "L":
                    w = max(int(p[2] * s), 1)
                    d.line(pts, fill=255, width=w, joint="curve")
                    r = w / 2
                    for x, y in (pts[0], pts[-1]):
                        d.ellipse((x - r, y - r, x + r, y + r), fill=255)

        def det(d, ox, oy, edge, prims_c=prims_c, tf=tf):
            for p in prims_c:
                if p[0] not in ("D", "DP"):
                    continue
                pts = [(x + ox, y + oy) for x, y in tf(p[1])]
                if p[0] == "D":
                    d.line(pts, fill=edge + (150,), width=max(int(p[2] * s), 1), joint="curve")
                else:
                    d.polygon(pts, fill=(0, 0, 0, 70))

        metal_shape(img, shape, bbox, metal, k, det)
