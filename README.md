# ★ Ribbon Designer

[🇬🇧 English](README.en.md) · **🇩🇪 Deutsch**

> **Ursprünglich entwickelt für die [EUDEF](https://portal.eudef.eu/)** von **sir_calcifer** (Discord) – schau vorbei auf
> **[portal.eudef.eu](https://portal.eudef.eu/)**!

Windows-Programm zum Gestalten von Ordensbändern und Bild-Ribbons für Clans, Einheiten und Communities
(z. B. Arma 3) – mit Kränzen, Sternen, Waffengattungs-Symbolen, Metallplaketten und Stoff-Texturen.
Export als PNG für Website, Forum oder Discord – und direkt **für Arma 3, Arma Reforger und Arma 4**.
Oberfläche auf **Deutsch oder Englisch**. *English description: [README.en.md](README.en.md)*

**[⬇ Neueste Version herunterladen (RibbonDesigner.exe)](../../releases/latest/download/RibbonDesigner.exe)**
– keine Installation nötig. Alle Änderungen stehen im [Changelog](CHANGELOG.md).

![Ribbon Designer](docs/screenshot.png)

![Beispiele](docs/beispiele.png)

## Starten
**Am einfachsten:** `RibbonDesigner.exe` aus den [Releases](../../releases/latest) herunterladen und doppelklicken.
Beim ersten Start kann Windows SmartScreen warnen: „Weitere Informationen“ → „Trotzdem ausführen“.

**Aus dem Quellcode:**
1. Python 3 für Windows installieren: https://www.python.org/downloads/
   (beim Installieren den Haken **„Add python.exe to PATH“** setzen)
2. `start.bat` doppelklicken. Beim ersten Start werden Pillow und sv-ttk (modernes Design) automatisch installiert.

## Eigene .exe bauen
`build_exe.bat` doppelklicken. Danach liegt `dist\RibbonDesigner.exe` bereit (inkl. Vorlagen),
die man ohne Python weitergeben kann.

## Oberfläche
- Modernes Windows-11-Design (sv-ttk) mit **Hell/Dunkel**-Umschalter oben rechts (wird gemerkt)
- Links die Einträge mit Vorschaubildern, in der Mitte die große Vorschau, darunter die Einstellungen in Reitern
- Ohne sv-ttk startet das Programm im normalen Windows-Design

## Texturen
Für Bild-Ribbons und Ordensbänder wählbar (Reiter „Textur“), mit Stärke-Regler:
Seide (feine Rippen), Grosgrain (grobe Rippen), Satin (glatt mit Glanz), Samt (weich, matt),
Leinen (Kreuzgewebe), Köper (diagonal), Glatt. Ordensbänder haben zusätzlich „Standard“.

## Streifen bearbeiten
Die Streifen erscheinen als Balken: klicken = auswählen, ziehen = verschieben, Kante ziehen = Breite ändern,
Doppelklick = Farbe. Dazu Schnellfarben, „＋ Links/Rechts“, „Gleich breit“ und fertige Muster.

## Mit der Maus
- In der Vorschau Kranz, Symbol, Sterne und Text einfach anfassen und verschieben
- **Drehen**: Element anklicken und am runden Griff ⟳ drehen (mit Umschalt in 15°-Schritten) oder das
  Mausrad über dem Element benutzen (5° je Raste, mit Umschalt 1°); dazu das Feld „Drehung (°)“
- **Mehrere Elemente**: Strg+Klick wählt mehrere aus (Strg+A = alle, Esc = keine) – sie werden gemeinsam
  verschoben und um ihre gemeinsame Mitte gedreht
- **Beliebig viele Symbole**: im Reiter „Weitere Symbole“ zusätzliche Symbole einzeln hinzufügen – jedes mit
  eigener Art, Farbe, Größe, Lage und Drehung
- **Strg+C / Strg+V**: Symbole, Kranz, Sterne, Text oder ganze Einträge kopieren und einfügen – auch als Bild in
  andere Programme, und Bilder aus anderen Programmen (Browser, Screenshot, Explorer) als Symbol einfügen
- **Spiegeln**: Symbole waagerecht oder senkrecht spiegeln – per Schalter, Rechtsklick oder Taste H / V
- **Entf** entfernt die Auswahl, **Rechtsklick** öffnet ein Menü
- Einträge in der Liste oder in der Ansicht „Ribbon-Leiste“ an eine andere Stelle ziehen
- Strg+Z / Strg+Y = Rückgängig / Wiederholen, Strg+S = Speichern, Strg+D = Kopieren, Strg+E = Export

## Drei Arten von Einträgen
- **Bild-Ribbon** (440×152, Export bis 1320×456) im Stil der Clan-Entwürfe:
  - Grund aus Streifen (senkrecht oder waagerecht, spiegelbar), Effekte Strahlen/Verlauf, Abdunklung am Rand
  - Seitenrand in frei wählbarer Farbe, schwarze und goldene Linie, Goldleisten oben/unten
  - Kranz mit Schleife in 5 Formen: Eichenlaub (Schwingen/Rund), Lorbeer (Schwingen/Rund), Palmzweige –
    in Gold, Silber, Bronze oder Weiß, Größe und Höhe einstellbar
  - Sterne weichen dem Kranz automatisch aus (werden bei Bedarf kleiner oder rücken nach oben)
  - Sterne: Reihe, „1 oben, 2 unten“, links und rechts, Kreis (Europasterne), unter dem Kranz
  - Symbol: rotes Kreuz, großer Stern, Eichenlaub-Zweig, **Waffengattungen** (Scharfschütze, Schütze, MG,
    Panzerabwehr/RPG, Panzer, Jet, Hubschrauber, Fallschirmjäger, Pionier, Fernmelder, Artillerie, Aufklärung,
    Drohne, Granate, Fadenkreuz, Kampfmesser, Logistik, Marine) und **Totenköpfe** (einzeln, mit Knochen,
    Gewehren, Messern oder Schwingen) als geprägtes Metall – einzeln, gekreuzt oder als Paar, auch mit einem zweiten, anderen Symbol –
    oder **eigenes Bild** (PNG, auf Wunsch gold/silber eingefärbt)
  - Text (z. B. „TK“ links und rechts, „1000 M“), Farbe, Größe, Position, Hintergrund: Metallplatte
    (Gold, Silber, dunkles Messing), schwarz mit Goldrand oder Schriftband
- **Ordensband**: klassische Bandschnalle aus Streifen mit Sternen/Eichenlaub-Auflagen und Rahmen – dazu dieselben
  Möglichkeiten wie beim Bild-Ribbon (Kranz, Sterne, Symbole, weitere Symbole, Text, Drehen, Spiegeln, Kopieren)
- **Bild**: fertiges PNG, z. B. die 48 Entwürfe im Ordner `vorlagen`

## Vorlagen
Menü „Vorlagen“:
- *Bild-Ribbons (bearbeitbar)*: Kampagne, Teamkill, Stunden 100–2000, Kampfsanitäter (0/1/2 Sterne),
  Hervorragende Dienste, Ausbilder Stufe 1–5, ein pompöser Leerrahmen
- *Bild-Ribbons (bearbeitbar)* außerdem: Waffengattungen (Infanterie, Scharfschütze, Panzerabwehr,
  Panzerbesatzung, Pilot, Hubschrauberpilot, Pionier, Fallschirmjäger) und Totenkopf-Varianten
- *Fertige Entwürfe (Bilder)*: 48 fertige Ribbons der EUDEF in Stoff-Optik
- *Ordensbänder*: vier Beispiel-Bandschnallen

## KI-Entwurf (läuft auf dem eigenen PC)
Knopf „✨ KI-Entwurf“: Ribbon beschreiben (z. B. „Sanitäter-Ribbon, rot-weiß, zwei Sterne“), bis zu drei Vorschläge ansehen
und einen als normal bearbeitbaren Eintrag übernehmen. Auch vorhandene Ribbons lassen sich so ändern.

**[➜ Anleitung: KI einrichten und verwenden](docs/KI-ANLEITUNG.md)**

![KI-Entwurf](docs/ki_entwurf.png)

Das Sprachmodell (4,2 oder 6,7 GB) wird nur auf Wunsch einmalig geladen. Danach läuft die KI kostenlos und ohne Internet,
Beschreibungen und Ribbons bleiben auf dem PC.

## Verleihungsurkunden
Menü „✒ Extras“ → „Verleihungsurkunde …“: Ribbon wählen, Dienstgrad, Name, Text und Datum eintragen, fertig. Dazu Clan-Logo,
Hoch- oder Querformat, zwölf Papiere (z. B. Pergament, Marmor, Leder; die Struktur lässt sich auch aufs Gold legen), Rahmenfarbe, Siegel und Schriften. Gespeichert wird als
PNG (Discord, Website) oder als PDF in A4 mit 300 dpi zum Drucken. Clan, Logo, Text und Gestaltung merkt sich das Programm.

![Verleihungsurkunde](docs/urkunde.png)

![Papiere](docs/papiere.jpg)

## Serien-Generator
Menü „✒ Extras“ → „Serie aus aktuellem Eintrag …“: macht aus einem Ribbon bis zu 12 Stufen. Je Stufe ändern sich
Sterne, Metall (Bronze → Silber → Gold), Text (z. B. 100, 200, 300) oder Zierlinien, auch kombiniert.

![Serien-Generator](docs/serie.png)

## Schriften
Im Reiter „Text“ stehen acht mitgelieferte Schriften zur Wahl (für Unterschriften auf Urkunden elf Handschriften), „Alle Schriften …“ zeigt zusätzlich alle auf dem PC
installierten. Fehlt eine Schrift auf einem anderen PC, erscheint dort die Standardschrift. Die mitgelieferten Schriften
haben eigene freie Lizenzen, siehe [schriften/LIZENZEN.txt](schriften/LIZENZEN.txt).

## Leiste und Export
- Reihenfolge in der Liste = Rang; unvollständige Reihe oben mittig; Bänder pro Reihe einstellbar
- Alle Arten lassen sich in einer Leiste mischen
- Export: aktueller Eintrag, alle einzeln, ganze Leiste (PNG, transparenter Hintergrund)
- Projekt speichern/öffnen als `.ribbons.json`

## Für Arma 3, Arma Reforger und Arma 4
Menü „Export“ → „Für Arma 3 / Arma Reforger / Arma 4 …“ (aktueller Eintrag, alle oder ganze Leiste):
- **Arma 3**: fertige `.paa`-Texturen (DXT5 mit Transparenz, Zweierpotenz-Größen) – der Ribbon Designer
  erzeugt sie selbst, mit installierten Arma 3 Tools auf Wunsch über das offizielle ImageToPAA.
  Dazu `config.cpp` (Mod mit allen Ribbons als Abzeichen/`CfgUnitInsignia`, mit dem Addon Builder packen),
  `description.ext` für einzelne Missionen und auf Wunsch `squad.xml` mit Squad-Logo.
  Formate: Abzeichen 256×256 oder 128×128, Squad-Logo 256×256, Texturen 512×256 und 1024×512
- **Arma Reforger / Arma 4 (Enfusion)**: `.tif` und `.png` in Zweierpotenz-Größe mit Transparenz; die
  Workbench macht daraus per „Register and Import“ `.edds`. Arma 4 erscheint voraussichtlich 2027 und nutzt
  wie Reforger die Enfusion-Engine.
- Im Zielordner liegt jeweils eine `LIESMICH.txt` mit Schritt-für-Schritt-Anleitung

## Nutzung und Rechte
Das Programm darf kostenlos genutzt werden, die damit erstellten Ribbons gehören dir. Der Quellcode ist
urheberrechtlich geschützt und darf ohne Zustimmung nicht verändert oder weitergegeben werden – Details in
[LICENSE](LICENSE). Ribbon Designer ist ein inoffizielles Fan-Tool und steht in keiner Verbindung zu
Bohemia Interactive; „Arma“ ist eine Marke der Bohemia Interactive a.s.

## Sprache / Language
Oben rechts (🌐) zwischen Deutsch und Englisch umschalten – die ganze Oberfläche, alle Menüs, Listen und
Vorlagen; Projektdateien bleiben in beiden Sprachen kompatibel. *In English: see [README.en.md](README.en.md).*

---

**Ribbon Designer – ursprünglich entwickelt für die [EUDEF](https://portal.eudef.eu/).**
Erstellt von **sir_calcifer** (Discord). © 2026 sir_calcifer. Alle Rechte vorbehalten.
Wenn dir das Tool gefällt, besuche die EUDEF auf [portal.eudef.eu](https://portal.eudef.eu/).
