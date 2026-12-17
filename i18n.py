"""Sprache der Oberfläche: Deutsch (Standard) oder Englisch.

Intern bleiben alle Werte deutsch (Projektdateien sind so in beiden Sprachen gleich);
übersetzt wird nur, was angezeigt wird:  T("Kranz") → "Wreath".
"""
from __future__ import annotations

import locale

LANG = "de"
LANGS = {"de": "Deutsch", "en": "English"}


def system_lang():
    try:
        code = (locale.getlocale()[0] or "")
    except (ValueError, TypeError):
        code = ""
    if not code:
        try:
            import ctypes
            code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
        except Exception:  # noqa: BLE001 – nur unter Windows vorhanden
            code = ""
    return "de" if code.lower().startswith(("de", "german")) else "en"


def set_lang(code):
    global LANG
    LANG = code if code in LANGS else "de"


def T(text):
    """Text in der aktuellen Sprache."""
    if LANG == "de" or not text:
        return text
    return EN.get(text, text)


EN = {
    # ------------------------------------------------------------ allgemein
    "Ursprünglich entwickelt für die {clan}": "Originally developed for the {clan}",
    "Ordensbänder und Bild-Ribbons für Clans und Einheiten": "Service ribbons and picture ribbons for clans and units",
    "Ordensband": "Service ribbon", "Bild-Ribbon": "Picture ribbon", "Bild": "Image",
    "☀  Hell": "☀  Light", "☾  Dunkel": "☾  Dark",
    "＋  Neu": "＋  New", "Bild importieren …": "Import image …",
    "▦  Vorlagen": "▦  Templates", "Bild-Ribbons (bearbeitbar)": "Picture ribbons (editable)",
    "Ordensbänder (bearbeitbar)": "Service ribbons (editable)", "Fertige Entwürfe (Bilder)": "Finished designs (images)",
    "🗀  Projekt": "🗀  Project", "Neues Projekt": "New project", "Öffnen …": "Open …", "Speichern": "Save",
    "Speichern unter …": "Save as …", "Rückgängig": "Undo", "Wiederholen": "Redo",
    "{clan}-Portal öffnen": "Open {clan} portal", "Über Ribbon Designer …": "About Ribbon Designer …",
    "Strg+N": "Ctrl+N", "Strg+O": "Ctrl+O", "Strg+S": "Ctrl+S", "Strg+Z": "Ctrl+Z", "Strg+Y": "Ctrl+Y",
    "⤓  Leiste exportieren": "⤓  Export rack", "⤓  Export": "⤓  Export",
    "Aktuellen Eintrag als PNG …": "Current entry as PNG …", "Alle Einträge einzeln als PNG …": "All entries as separate PNGs …",
    "Ribbon-Leiste als PNG …": "Ribbon rack as PNG …", "Für Arma 3 / Arma Reforger / Arma 4 …": "For Arma 3 / Arma Reforger / Arma 4 …",
    "Leiste: Höhe je Ribbon (px)": "Rack: height per ribbon (px)", "Exportgröße": "Export size",
    "Einträge": "Entries", "Reihenfolge = Rang in der Leiste": "Order = rank in the rack", "Name": "Name",
    "↑  Hoch": "↑  Up", "↓  Runter": "↓  Down", "⧉  Kopieren": "⧉  Duplicate", "🗑  Löschen": "🗑  Delete",
    "Vorschau": "Preview", "Aktueller Eintrag": "Current entry", "Ribbon-Leiste": "Ribbon rack", "Pro Reihe": "Per row",
    # Streifen-Editor
    "Klicken = auswählen · Ziehen = verschieben · Kante ziehen = Breite · Doppelklick = Farbe":
        "Click = select · Drag = move · Drag edge = width · Double-click = colour",
    "Ausgewählt": "Selected", "Breite": "Width", "Schnellfarben": "Quick colours", "＋ Links": "＋ Left",
    "＋ Rechts": "＋ Right", "Löschen": "Delete", "Gleich breit": "Equal width", "Muster": "Pattern",
    "gespiegelt (automatisch)": "mirrored (automatic)", "Streifenfarbe wählen": "Choose stripe colour",
    "Einfarbig": "Plain", "Rand + Mitte": "Edge + centre", "Drei Streifen": "Three stripes",
    "Fünf Streifen": "Five stripes", "Mittelstreifen": "Centre stripe", "Feine Linien": "Fine lines",
    # Formular
    "Bilder": "Images", "Durchsuchen …": "Browse …",
    "  Streifen  ": "  Stripes  ", "  Auflagen  ": "  Devices  ", "  Textur  ": "  Texture  ",
    "  Grund  ": "  Base  ", "  Rand  ": "  Edge  ", "  Kranz  ": "  Wreath  ", "  Sterne  ": "  Stars  ",
    "  Symbol  ": "  Symbol  ", "  Text  ": "  Text  ",
    "Von links nach rechts. Mit „Spiegeln“ gibst du nur die linke Hälfte ein, der letzte Streifen ist dann die Mitte.":
        "Left to right. With “Mirror” you only enter the left half, the last stripe is the centre.",
    "Spiegeln": "Mirror", "Auflage": "Device", "Anzahl": "Count", "Metall": "Metal", "Rahmen": "Frame",
    "Stoff": "Fabric", "Glanz / Stärke": "Shine / strength", "Senkrecht": "Vertical", "Effekt": "Effect",
    "Abdunklung": "Vignette", "Farbe": "Colour", "Breite (% je Seite)": "Width (% per side)",
    "Schwarze Linie": "Black line", "Goldene Linie": "Golden line", "Goldleisten oben/unten": "Gold bars top/bottom",
    "Kranz anzeigen": "Show wreath", "Form": "Shape", "Größe": "Size", "Versatz waagerecht": "Offset horizontal",
    "Versatz senkrecht": "Offset vertical", "Drehung (°)": "Rotation (°)", "Anordnung": "Arrangement",
    "Art": "Type", "Zweites Symbol": "Second symbol", "Eigenes Bild": "Custom image",
    "Metall / Einfärben": "Metal / tint", "Text": "Text", "Position": "Position", "Hintergrund": "Background",
    "Stärke": "Strength",
    "Seide = feine Rippen wie echte Bänder · Grosgrain = grobe Rippen · Satin = glatt mit Glanz\nSamt = weich und matt · Leinen = Kreuzgewebe · Köper = diagonale Bindung · Glatt = ohne Struktur":
        "Silk = fine ribs like real ribbons · Grosgrain = coarse ribs · Satin = smooth with shine\nVelvet = soft and matt · Linen = cross weave · Twill = diagonal weave · Smooth = no structure",
    "Fertiges Bild": "Finished image",
    "Wird in der Leiste auf Ribbon-Größe gebracht und unverändert exportiert.":
        "Scaled to ribbon size in the rack and exported unchanged.",
    "Anderes Bild wählen …": "Choose another image …",
    # Werte (Auswahllisten)
    "Eichenlaub – Schwingen": "Oak leaves – swept", "Eichenlaub – Rund": "Oak leaves – round",
    "Lorbeer – Schwingen": "Laurel – swept", "Lorbeer – Rund": "Laurel – round", "Palmzweige": "Palm fronds",
    "Reihe": "Row", "1 oben, 2 unten": "1 top, 2 bottom", "Links und rechts": "Left and right",
    "Kreis (Europa)": "Circle (Europe)", "Unter dem Kranz": "Below the wreath",
    "Keins": "None", "Rotes Kreuz": "Red cross", "Stern (groß)": "Star (large)", "Eichenlaub-Zweig": "Oak leaf cluster",
    "Scharfschütze": "Sniper", "Schütze (Gewehr)": "Rifleman (rifle)", "MG-Schütze": "Machine gunner",
    "Panzerabwehr (RPG)": "Anti-tank (RPG)", "Panzer": "Tank", "Flugzeug / Jet": "Aircraft / jet",
    "Hubschrauber": "Helicopter", "Fallschirmjäger": "Paratrooper", "Pionier": "Engineer",
    "Fernmelder / Funker": "Signals / radio", "Artillerie": "Artillery", "Aufklärung": "Recon", "Drohne": "Drone",
    "Granate": "Grenade", "Fadenkreuz": "Crosshair", "Kampfmesser": "Combat knife",
    "Logistik / Fahrzeug": "Logistics / vehicle", "Marine (Anker)": "Navy (anchor)", "Totenkopf": "Skull",
    "Totenkopf mit Knochen": "Skull and bones", "Totenkopf mit Gewehren": "Skull with rifles",
    "Totenkopf mit Messern": "Skull with knives", "Totenkopf mit Schwingen": "Skull with wings",
    "Gleiches Symbol": "Same symbol", "Einzeln": "Single", "Gekreuzt": "Crossed", "Paar nebeneinander": "Pair side by side",
    "Original": "Original", "Gold": "Gold", "Silber": "Silver", "Bronze": "Bronze", "Weiß": "White", "Dunkel": "Dark",
    "Mitte": "Centre", "Unten": "Bottom", "Oben": "Top", "Keine": "None", "Kein": "None",
    "Metallplatte Gold": "Metal plate gold", "Metallplatte Silber": "Metal plate silver",
    "Messing dunkel": "Dark brass", "Schwarz mit Goldrand": "Black with gold rim",
    "Schriftband Gold": "Scroll banner gold", "Schriftband Silber": "Scroll banner silver",
    "Seide": "Silk", "Grosgrain": "Grosgrain", "Satin": "Satin", "Samt": "Velvet", "Leinen": "Linen",
    "Köper (diagonal)": "Twill (diagonal)", "Glatt": "Smooth", "Standard": "Standard",
    "Strahlen": "Rays", "Verlauf": "Gradient", "Strahlen + Verlauf": "Rays + gradient",
    "Stern": "Star", "Eichenlaub": "Oak leaves", "Eichenlaub + Stern": "Oak leaves + star",
    # Vorlagen
    "Neues Bild-Ribbon": "New picture ribbon", "Neues Band": "New ribbon",
    "Kampagne": "Campaign", "Teamkill (TK)": "Teamkill (TK)", "Teamkill": "Teamkill",
    "Stunden 100": "Hours 100", "Stunden 200": "Hours 200", "Stunden 300": "Hours 300", "Stunden 400": "Hours 400",
    "Stunden 500": "Hours 500", "Stunden 1000": "Hours 1000", "Stunden 2000": "Hours 2000",
    "Kampfsanitäter": "Combat medic", "Kampfsanitäter 1 Stern": "Combat medic 1 star",
    "Kampfsanitäter 2 Sterne": "Combat medic 2 stars", "Hervorragende Dienste": "Outstanding service",
    "Ausbilder Stufe 1": "Instructor level 1", "Ausbilder Stufe 2": "Instructor level 2",
    "Ausbilder Stufe 3": "Instructor level 3", "Ausbilder Stufe 4": "Instructor level 4",
    "Ausbilder Stufe 5": "Instructor level 5", "Leerer Rahmen (pompös)": "Empty frame (ornate)", "Pompös": "Ornate",
    "Infanterie (gekreuzte Gewehre)": "Infantry (crossed rifles)", "Infanterie": "Infantry",
    "Panzerabwehr": "Anti-tank", "Panzerbesatzung": "Tank crew", "Pilot (Jet)": "Pilot (jet)", "Pilot": "Pilot",
    "Hubschrauberpilot": "Helicopter pilot", "Totenkopf (Spezialeinheit)": "Skull (special forces)",
    "Spezialeinheit": "Special forces", "Totenkopf Gewehre": "Skull rifles",
    "Totenkopf mit Schwingen (Gold)": "Skull with wings (gold)", "Totenkopf Schwingen": "Skull wings",
    "Teamkill mit Plakette": "Teamkill with plate",
    "Einsatzband": "Deployment ribbon", "Tapferkeit": "Valour", "Dienstzeit": "Length of service",
    "Verwundung": "Wounded",
    " (Kopie)": " (copy)",
    # Meldungen
    "„{name}“ löschen?": "Delete “{name}”?",
    "Über Ribbon Designer": "About Ribbon Designer",
    "Ordensbänder und Bild-Ribbons gestalten und als PNG für die Website oder für Arma exportieren.":
        "Design service ribbons and picture ribbons and export them as PNG for your website or for Arma.",
    "{clan}-Portal besuchen": "Visit the {clan} portal", "Schließen": "Close",
    "Änderungen am Projekt speichern?": "Save changes to the project?",
    "Änderungen am aktuellen Projekt vorher speichern?": "Save changes to the current project first?",
    "Fehler beim Zeichnen: {err}": "Drawing error: {err}",
    "Tipp: Ribbons in der Leiste mit der Maus an eine andere Stelle ziehen, um die Reihenfolge zu ändern.":
        "Tip: drag ribbons in the rack with the mouse to change their order.",
    "Tipp: Elemente mit der Maus ziehen · am Griff ⟳ oder mit dem Mausrad drehen (Umschalt = 15°-Schritte bzw. "
    "fein) · Strg+Klick = mehrere · Strg+A = alle · Strg+C / Strg+V = kopieren / einfügen (auch Bilder aus anderen "
    "Programmen) · H / V = spiegeln · Entf = entfernen · Rechtsklick = Menü":
        "Tip: drag elements with the mouse · rotate with the ⟳ handle or the mouse wheel (Shift = 15° steps or fine) "
        "· Ctrl+click = several · Ctrl+A = all · Ctrl+C / Ctrl+V = copy / paste (also images from other programs) "
        "· H / V = mirror · Del = remove · right-click = menu",
    "nicht gespeichert": "not saved",
    "{n} Einträge   ·   Projekt: {name}   ·   Ausgewählt: {sel} ({typ})":
        "{n} entries   ·   Project: {name}   ·   Selected: {sel} ({typ})",
    "Kranz": "Wreath", "Symbol": "Symbol", "Sterne": "Stars",
    "PNG-Bild": "PNG image", "Export fehlgeschlagen:\n{err}": "Export failed:\n{err}",
    "Gespeichert: {path}": "Saved: {path}", "Ordner für die PNG-Dateien": "Folder for the PNG files",
    "Exportiere {i}/{n} …": "Exporting {i}/{n} …", "{n} Dateien gespeichert in {folder}": "{n} files saved in {folder}",
    "ribbon_leiste.png": "ribbon_rack.png",
    "Ribbon-Projekt": "Ribbon project",
    "Datei konnte nicht gelesen werden:\n{err}": "Could not read the file:\n{err}",
    "Speichern fehlgeschlagen:\n{err}": "Saving failed:\n{err}",
    "Das Programm konnte nicht starten:\n\n": "The program could not start:\n\n",
    # Arma-Export
    "Für Arma exportieren": "Export for Arma",
    "Spiel": "Game", "Arma 3": "Arma 3", "Arma Reforger / Arma 4 (Enfusion)": "Arma Reforger / Arma 4 (Enfusion)",
    "Was": "What", "Alle Einträge einzeln": "All entries separately",
    "Format": "Format", "Kürzel (Mod/Klassen)": "Tag (mod/classes)", "Autor": "Author", "Zielordner": "Target folder",
    "Exportieren": "Export", "Abbrechen": "Cancel",
    "Abzeichen / Insignia 256×256": "Insignia 256×256", "Abzeichen / Insignia 128×128": "Insignia 128×128",
    "Squad-Logo (squad.xml) 256×256": "Squad logo (squad.xml) 256×256",
    "Textur 512×256": "Texture 512×256", "Textur 1024×512": "Texture 1024×512",
    "Textur 2048×1024": "Texture 2048×1024", "Quadratisch 512×512": "Square 512×512",
    "Offizielles ImageToPAA aus den Arma 3 Tools benutzen": "Use the official ImageToPAA from Arma 3 Tools",
    "Arma 3 Tools nicht gefunden – .paa wird vom Ribbon Designer selbst erzeugt (DXT5).":
        "Arma 3 Tools not found – the Ribbon Designer creates the .paa itself (DXT5).",
    "Arma 3: .paa-Texturen, config.cpp (Mod), description.ext (Mission), squad.xml. Größen sind Zweierpotenzen.":
        "Arma 3: .paa textures, config.cpp (mod), description.ext (mission), squad.xml. Sizes are powers of two.",
    "Arma Reforger / Arma 4: .tif und .png in Zweierpotenz-Größe – die Workbench macht daraus .edds.":
        "Arma Reforger / Arma 4: .tif and .png at power-of-two size – the Workbench turns them into .edds.",
    "Arma 4 erscheint voraussichtlich 2027 und nutzt wie Reforger die Enfusion-Engine.":
        "Arma 4 is expected in 2027 and uses the Enfusion engine like Reforger.",
    "Bitte einen Zielordner wählen.": "Please choose a target folder.",
    "{n} Ribbons für {game} exportiert nach:\n{folder}\n\nAnleitung: LIESMICH.txt im Ordner.":
        "{n} ribbons exported for {game} to:\n{folder}\n\nInstructions: README.txt in the folder.",
    "LIESMICH.txt": "README.txt",
    # Weitere Symbole, Zwischenablage
    "  Weitere Symbole  ": "  More symbols  ", "＋ Symbol hinzufügen": "＋ Add symbol",
    "Noch keine weiteren Symbole. Mit „＋ Symbol hinzufügen“ beliebig viele Symbole einzeln hinzufügen – jedes mit "
    "eigener Art, Farbe, Größe, Lage und Drehung.":
        "No additional symbols yet. Use “＋ Add symbol” to add as many symbols as you like – each with its own type, "
        "colour, size, position and rotation.",
    "Jedes Symbol lässt sich auch in der Vorschau einzeln anfassen, verschieben und drehen.":
        "Every symbol can also be grabbed, moved and rotated on its own in the preview.",
    "{n} Elemente": "{n} elements", "(eingefügtes Bild)": "(pasted image)",
    "Kopieren": "Copy", "Einfügen": "Paste", "Duplizieren": "Duplicate", "Entfernen": "Remove",
    "Alles auswählen": "Select all", "Strg+C": "Ctrl+C", "Strg+V": "Ctrl+V", "Strg+A": "Ctrl+A", "Entf": "Del",
    "{n} Element(e) kopiert – mit Strg+V einfügen, auch in anderen Programmen als Bild.":
        "{n} element(s) copied – paste with Ctrl+V, also into other programs as an image.",
    "Eintrag „{name}“ kopiert – mit Strg+V einfügen, auch in anderen Programmen als Bild.":
        "Entry “{name}” copied – paste with Ctrl+V, also into other programs as an image.",
    "Kopieren fehlgeschlagen:\n{err}": "Copy failed:\n{err}",
    "Die Zwischenablage enthält kein Bild und kein Symbol.": "The clipboard holds no image and no symbol.",
    "Eintrag eingefügt.": "Entry pasted.", "Eingefügtes Bild": "Pasted image",
    "{n} Element(e) eingefügt.": "{n} element(s) pasted.",
    "{copyright} · Erstellt von {author} (Discord)": "{copyright} · Created by {author} (Discord)",
    "Waagerecht spiegeln": "Mirror horizontally", "Senkrecht spiegeln": "Mirror vertically",
}
