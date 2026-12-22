"""Serien-Generator: macht aus einem Eintrag mehrere Stufen (Sterne, Metall, Zahlen, Zierlinien).

Kommt ohne Fenster aus, die Oberfläche steht in serie_dialog.py.
"""
from __future__ import annotations

import copy

import badge_render as B
import ki

MAX_STEPS = 12
LAYOUT_KEYS = [f"{part}_{key}" for part in ("wreath", "star", "symbol", "text") for key in ("size", "x", "y", "rot")] + [
    "star_layout", "text_pos", "text_plate", "wreath_style"]
METALS = ["Bronze", "Silber", "Gold"]


def roman(n):
    out = ""
    for value, sign in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + sign, n - value
    return out


def split_values(text):
    """„100, 200; 300“ → ["100", "200", "300"]"""
    return [v for v in (" ".join(p.split()) for p in text.replace(";", ",").replace("\n", ",").split(",")) if v]


def metal_for(i, n):
    """Metall der Stufe i (ab 0) von n: gleichmäßig von Bronze bis Gold, die höchste Stufe ist immer Gold."""
    return METALS[2 - (n - 1 - i) * 3 // n]


def _fill(pattern, name, i, value):
    for key, v in (("{name}", name), ("{stufe}", str(i + 1)), ("{römisch}", roman(i + 1)), ("{roman}", roman(i + 1)),
                   ("{level}", str(i + 1)), ("{wert}", value), ("{value}", value)):
        pattern = pattern.replace(key, v)
    return " ".join(pattern.split())


def _set_metal(item, metal):
    item["wreath_metal"] = item["star_metal"] = metal
    if item.get("symbol") in B.WEAPON_SYMBOLS:   # Kreuz und eigene Bilder behalten ihre Farbe
        item["symbol_tint"] = metal
    for ex in item.get("extra_symbols") or []:
        if ex.get("tint") in B.METALS or ex.get("symbol") in B.WEAPON_SYMBOLS:
            ex["tint"] = metal
    if item.get("type") == "streifen":
        item["metal"] = metal
        if item.get("frame", "Kein") != "Kein":
            item["frame"] = metal


def _set_stars(item, n):
    if item.get("type") == "streifen" and "Stern" in item.get("device", "") and not item.get("stars"):
        if item["device"] == "Stern" and n <= 5:
            item["count"] = n   # Sterne liegen als Auflage auf dem Band
            return
        item["device"] = "Eichenlaub" if "Eichenlaub" in item["device"] else "Keine"
    item["stars"] = n


def _set_lines(item, n, color):
    """n Zierlinien in der Mitte, der Grund behält seine wichtigste Farbe."""
    badge = item.get("type") == "abzeichen"
    key = "bg_stripes" if badge else "stripes"
    base = max(item[key], key=lambda s: s["width"])["color"]
    item[key] = B._gold_lines(n, base, color)
    item["bg_mirror" if badge else "mirror"] = False
    if badge:
        item["bg_vertical"] = True


def needs_layout(item, opts):
    """Kommen Sterne oder Text neu dazu, müssen die vorhandenen Elemente Platz machen."""
    device = item.get("type") == "streifen" and item.get("device", "Keine") != "Keine"
    busy = item.get("wreath") or item.get("symbol", "Keins") != "Keins"
    new_stars = opts.get("stars") and not item.get("stars") and not device
    new_text = opts.get("text") and not item.get("text")
    return bool(new_stars and (busy or item.get("text") or new_text) or new_text and (busy or item.get("stars")))


def _arrange(items):
    """Eine gemeinsame Anordnung für alle Stufen, damit die Serie einheitlich aussieht: Berechnet wird sie für
    die meisten Sterne und den längsten Text. Ungerade Anzahlen ergeben immer eine mittige Reihe."""
    ref = copy.deepcopy(items[0])
    most = max(int(it.get("stars", 0)) for it in items)
    if any(it.get("stars", 0) != most for it in items):
        ref["stars"] = most + 1 - most % 2
    ref["text"] = max((it.get("text", "") for it in items), key=len)
    ki.layout(ref)
    for it in items:
        it.update({key: ref[key] for key in LAYOUT_KEYS if key in ref})


def make(source, opts):
    """Liste neuer Einträge. opts:
    steps: Anzahl · name: Muster mit {name}, {stufe}, {römisch}, {wert} · values: Werte je Stufe
    stars: bool, stars_from, stars_step · metal: bool · text: bool, text_pattern · lines: bool, lines_color
    layout: Größe und Lage der Elemente neu berechnen"""
    values = opts.get("values") or []
    n = max(1, min(MAX_STEPS, int(opts.get("steps", 3))))
    out = []
    for i in range(n):
        it = copy.deepcopy(source)
        value = values[i] if i < len(values) else str(i + 1)
        it["name"] = _fill(opts.get("name") or "{name} {stufe}", source.get("name", ""), i, value)
        if opts.get("lines"):
            _set_lines(it, i + 1, opts.get("lines_color", "#d4af37"))
        if opts.get("stars"):
            _set_stars(it, max(0, min(16, int(opts.get("stars_from", 1)) + i * int(opts.get("stars_step", 1)))))
        if opts.get("metal"):
            _set_metal(it, metal_for(i, n))
        if opts.get("text"):
            it["text"] = _fill(opts.get("text_pattern") or "{wert}", source.get("name", ""), i, value)
        out.append(it)
    if opts.get("layout"):
        _arrange(out)
    return out
