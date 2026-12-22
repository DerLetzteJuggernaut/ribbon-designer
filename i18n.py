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
    # Lokale KI
    "✨  KI-Entwurf": "✨  AI design", "KI-Entwurf": "AI design", "Lokale KI einrichten": "Set up the local AI",
    "Die KI macht aus einer Beschreibung einen Entwurf, den du danach normal bearbeiten kannst. Sie läuft nur auf deinem "
    "PC: Deine Texte und Ribbons verlassen ihn nicht, und es entstehen keine Kosten. Dafür wird einmalig ein Sprachmodell "
    "aus dem Internet geladen.":
        "The AI turns a description into a design that you can then edit as usual. It runs only on your PC: your texts and "
        "ribbons never leave it, and there are no costs. For this, a language model is downloaded once from the internet.",
    "Groß: beste Entwürfe, für Grafikkarten ab 10 GB Speicher (z. B. RTX 4070)":
        "Large: best designs, for graphics cards with 10 GB of memory or more (e.g. RTX 4070)",
    "Klein: für schwächere Grafikkarten oder ohne Grafikkarte, dann langsamer":
        "Small: for weaker graphics cards, or without one (slower)",
    "bereits geladen": "already downloaded", "Download {size}": "Download {size}",
    "Laden und einrichten": "Download and set up", "KI vom PC löschen": "Delete the AI from this PC", "Zurück": "Back",
    "Verbinde …": "Connecting …", "Lade {name}: {done} von {total}": "Downloading {name}: {done} of {total}",
    "Geladen werden llama.cpp (MIT-Lizenz) von GitHub und Gemma 4 von Google (Apache-2.0-Lizenz) von Hugging Face.\n"
    "Speicherort: {path}":
        "Downloads llama.cpp (MIT licence) from GitHub and Google's Gemma 4 (Apache 2.0 licence) from Hugging Face.\n"
        "Location: {path}",
    "Abgebrochen. Beim nächsten Mal geht der Download an dieser Stelle weiter.":
        "Cancelled. Next time the download continues from here.",
    "Alle KI-Dateien von diesem PC löschen? Deine Ribbons bleiben erhalten.":
        "Delete all AI files from this PC? Your ribbons are kept.",
    "Was für ein Ribbon soll es werden?": "What kind of ribbon would you like?", "KI-Modell …": "AI model …",
    "Beispiele:": "Examples:",
    "Sanitäter-Ribbon, rot-weiß, zwei Sterne": "Medic ribbon, red and white, two stars",
    "Auszeichnung für den besten Hubschrauberpiloten": "Award for the best helicopter pilot",
    "1000 Stunden Einsatz, prunkvoll": "1000 hours of service, ornate",
    "Stil": "Style", "Vorschläge": "Suggestions", "Gemischt": "Mixed", "Nah an den Vorlagen": "Close to the templates",
    "Frei und kreativ": "Free and creative",
    "Aktuellen Eintrag ändern statt neu entwerfen": "Change the current entry instead of starting fresh",
    "✨  Entwerfen": "✨  Design",
    "„Gemischt“: Der erste Vorschlag bleibt nah an den Vorlagen, der dritte ist eine eigene Idee.":
        "“Mixed”: the first suggestion stays close to the templates, the third is an idea of its own.",
    "Bitte zuerst beschreiben, was du dir vorstellst.": "Please describe what you have in mind first.",
    "Fertige Bilder kann die KI nicht ändern. Bitte ein Bild-Ribbon oder Ordensband auswählen.":
        "The AI cannot change finished images. Please select a picture ribbon or service ribbon.",
    "Die KI wird gestartet. Das dauert beim ersten Mal etwas länger …":
        "Starting the AI. This takes a little longer the first time …",
    "Vorschlag {i} von {n} entsteht …": "Creating suggestion {i} of {n} …",
    "Nicht möglich: {text}": "Not possible: {text}", "＋ Übernehmen": "＋ Use this",
    "„{name}“ ist jetzt in deiner Liste und normal bearbeitbar.": "“{name}” is now in your list and can be edited as usual.",
    "Fertig. Klick auf „Übernehmen“ legt den Entwurf als neuen Eintrag an.":
        "Done. Click “Use this” to add the design as a new entry.",
    "Abgebrochen.": "Cancelled.", "Fehler: {err}": "Error: {err}",
    "Die geladene Datei ist beschädigt (Prüfsumme falsch). Bitte noch einmal versuchen.":
        "The downloaded file is damaged (wrong checksum). Please try again.",
    "Die Verbindung wurde unterbrochen. Beim nächsten Versuch geht es an dieser Stelle weiter.":
        "The connection was interrupted. The next attempt continues from here.",
    "llama-server wurde nicht gefunden. Bitte llama.cpp installieren.": "llama-server was not found. Please install llama.cpp.",
    "Im Archiv von llama.cpp fehlt llama-server.exe.": "llama-server.exe is missing from the llama.cpp archive.",
    "Nicht genug freier Speicherplatz für das KI-Modell.": "Not enough free disk space for the AI model.",
    "Die KI konnte nicht starten. Einzelheiten stehen in der Datei server.log im KI-Ordner.":
        "The AI could not start. See server.log in the AI folder for details.",
    "Die KI antwortet nicht.": "The AI does not respond.",
    "Die Verbindung zur KI ist abgebrochen.": "The connection to the AI was lost.",
    "Die Antwort der KI war unvollständig. Bitte noch einmal versuchen.": "The AI's answer was incomplete. Please try again.",
    # Schriften
    "Schrift": "Font", "Alle Schriften …": "All fonts …", "fehlt auf diesem PC": "missing on this PC",
    "Schrift wählen": "Choose font", "Suchen": "Search", "Auswählen": "Select",
    "Verdienst 1000 Stunden": "Merit 1000 hours",
    # Serie
    "✒  Extras": "✒  Extras", "Serie aus aktuellem Eintrag …": "Series from current entry …", "Serie erzeugen": "Create series", "Serie aus „{name}“": "Series from “{name}”",
    "Stufe {stufe}": "level {level}", "{wert}": "{value}", "Stufe 1–5": "Level 1–5",
    "Bronze, Silber, Gold": "Bronze, silver, gold", "Stunden": "Hours", "Werte je Stufe": "Values per level",
    "Freiwillig, mit Komma getrennt, z. B. 100, 200, 300": "Optional, separated by commas, e.g. 100, 200, 300",
    "{stufe} = 1, 2, 3 · {römisch} = I, II, III · {wert} = Wert der Stufe":
        "{level} = 1, 2, 3 · {roman} = I, II, III · {value} = value of the level",
    "Was ändert sich je Stufe?": "What changes per level?", "ab": "from", "je Stufe +": "per level +",
    "Bronze → Silber → Gold": "Bronze → silver → gold", "Zierlinien": "Accent lines",
    "ersetzen die Streifen des Grundes": "replace the stripes of the base",
    "Größe und Lage der Elemente automatisch anpassen": "Adjust size and position of the elements automatically",
    "Ausgangs-Eintrag durch die Serie ersetzen": "Replace the original entry with the series",
    "＋ {n} Ribbons in die Liste": "＋ Add {n} ribbons to the list",
    "Aus einem fertigen Bild lässt sich keine Serie machen. Bitte ein Bild-Ribbon oder Ordensband auswählen.":
        "A finished image cannot be turned into a series. Please select a picture ribbon or service ribbon.",
    # Urkunde
    "Verleihungsurkunde …": "Award certificate …", "Verleihungsurkunde (PNG / PDF) …": "Award certificate (PNG / PDF) …",
    "Verleihungsurkunde": "Award Certificate", "Urkunde": "Certificate", "Verleihung": "Award", "Gestaltung": "Design",
    "Dienstgrad": "Rank", "Datum": "Date", "Unterschrift von": "Signed by", "Funktion": "Role",
    "Clanführung": "Clan leadership", "Unterschrift einsetzen": "Insert signature",
    "Ausgeschaltet bleibt die Linie frei, um von Hand zu unterschreiben.": "Off leaves the line empty for signing by hand.",
    "Für herausragende Leistungen und treuen Dienst\nwird das Ribbon „{ribbon}“ verliehen.":
        "The ribbon “{ribbon}” is awarded\nfor outstanding achievement and loyal service.",
    "{ribbon}, {name} und {dienstgrad} werden automatisch ersetzt.": "{ribbon}, {name} and {rank} are filled in automatically.",
    "Clanname": "Clan name", "Clan-Logo": "Clan logo", "Überschrift": "Heading", "Papier": "Paper",
    "Rahmenfarbe": "Frame colour", "Goldenes Siegel": "Golden seal", "Schrift Überschrift": "Heading font",
    "Schrift Name": "Name font", "Schrift Unterschrift": "Signature font", "Schrift Text": "Text font", "A4 hoch": "A4 portrait", "A4 quer": "A4 landscape",
    "Elfenbein": "Ivory", "⤓  Als PNG speichern …": "⤓  Save as PNG …", "⤓  Als PDF speichern …": "⤓  Save as PDF …",
    "PDF-Dokument": "PDF document", "Urkunde wird gespeichert …": "Saving certificate …",
    "Papierstruktur": "Paper texture", "Struktur auf dem Gold": "Texture on the gold",
    "Pergament": "Parchment", "Büttenpapier": "Handmade paper", "Marmor": "Marble",
    "Kraftpapier": "Kraft paper", "Tarnmuster (dezent)": "Camouflage (subtle)", "Marmor schwarz": "Black marble",
    "Leder dunkelbraun": "Dark brown leather", "Samt dunkelblau": "Dark blue velvet",
    "Das Logo wurde nicht gefunden oder ist kein Bild.": "The logo was not found or is not an image.",
}
