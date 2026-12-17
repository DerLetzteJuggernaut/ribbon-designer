# Changelog – Ribbon Designer

Jeder Push auf `main` baut automatisch eine neue `RibbonDesigner.exe` und veröffentlicht sie unter
[Releases](../../releases). Die Build-Nummer entspricht dem Release `build-N`.

## Build 17 – 17.12.2026
- Copyright und Ersteller: „© 2026 sir_calcifer · Erstellt von sir_calcifer (Discord)“ unten im Programm,
  im Fenster „Über Ribbon Designer“, in der README, in den Release-Texten, in den Arma-Exporten und in den
  Metadaten jeder exportierten PNG-Datei

## Build 16 – 17.12.2026
- **Symbole spiegeln**: Schalter „Waagerecht spiegeln“ und „Senkrecht spiegeln“ für das Hauptsymbol und jedes
  weitere Symbol, mit Drehung kombinierbar
- In der Vorschau: ausgewählte Elemente mit **H** (waagerecht) oder **V** (senkrecht) spiegeln, auch über das
  Rechtsklick-Menü. Bei mehreren Elementen wird zusätzlich ihre Anordnung gespiegelt (links ↔ rechts bzw.
  oben ↔ unten)

## Build 15 – 17.12.2026
- Jeder Build prüft jetzt automatisch unter Windows Zwischenablage (Strg+C/Strg+V) und Arma-3-Export

## Build 14 – 17.12.2026
- **Beliebig viele Symbole**: neuer Reiter „Weitere Symbole“ – zusätzlich zum Hauptsymbol beliebig viele Symbole
  einzeln hinzufügen, kopieren und löschen, jedes mit eigener Art (auch gekreuzt/Paar oder eigenes Bild),
  Metall/Farbe, Größe, Lage und Drehung; jedes lässt sich in der Vorschau einzeln anfassen, verschieben und drehen
- **Strg+C / Strg+V**: ausgewählte Symbole, Kranz, Sterne und Text kopieren und einfügen – im selben Ribbon,
  in ein anderes oder in einen zweiten Ribbon Designer. Ohne Auswahl wird der ganze Eintrag kopiert
- **Auch mit anderen Programmen**: Kopiertes landet zusätzlich als Bild (mit Transparenz) in der Zwischenablage,
  z. B. für Discord, Paint oder Word. Bilder aus Browser, Screenshot-Tool oder Explorer lassen sich mit Strg+V
  als Symbol einfügen (in einem Ordensband/Bild-Eintrag als neues Bild). Eingefügte Bilder werden im Projekt
  gespeichert und funktionieren auch auf anderen PCs
- **Entf** entfernt ausgewählte Elemente, **Rechtsklick** in der Vorschau öffnet ein Menü (Kopieren, Einfügen,
  Duplizieren, Entfernen, Alles auswählen, Symbol hinzufügen)
- Behoben: Absturz der Vorschau, wenn Kranz oder Symbol ganz an den Rand bzw. darüber hinaus geschoben wurde
- Beschriftung der Auswahl steht jetzt unter dem Element und verdeckt den Dreh-Griff nicht mehr
- In Text-Eingabefeldern funktionieren Strg+C / Strg+V weiterhin ganz normal für Text

## Build 13 – 17.12.2026
- **Drehen mit der Maus**: Kranz, Symbol, Sterne und Text anklicken und am runden Griff ⟳ drehen
  (Umschalt = 15°-Schritte) oder mit dem Mausrad (5° je Raste, Umschalt = 1°); neues Feld „Drehung (°)“
  in den Reitern Kranz, Sterne, Symbol und Text
- **Mehrere Elemente auf einmal**: Strg+Klick wählt mehrere aus (Strg+A = alle, Esc = keine) – gemeinsam
  verschieben und um die gemeinsame Mitte drehen
- **Export für Arma 3**: `.paa`-Texturen (DXT5 mit Transparenz, ohne Zusatzprogramm; mit Arma 3 Tools
  optional über ImageToPAA), `config.cpp` mit allen Ribbons als Abzeichen (`CfgUnitInsignia`),
  `description.ext` für Missionen, `squad.xml` mit Squad-Logo und Anleitung
- **Export für Arma Reforger / Arma 4 (Enfusion)**: `.tif` und `.png` in Zweierpotenz-Größe für den Import in
  die Workbench, mit Anleitung
- **English**: Oberfläche komplett auf Englisch umschaltbar (oben rechts 🌐), die Sprache wird gemerkt;
  beim ersten Start richtet sie sich nach der Windows-Sprache
- Projektdateien bleiben zwischen Deutsch und Englisch kompatibel (Version 5, ältere Projekte öffnen weiter)

## Build 12 – 17.12.2026
- **Ursprünglich entwickelt für die [EUDEF](https://portal.eudef.eu/)**: goldener Hinweis mit Link oben im
  Programm, Hinweis unten rechts, Fenstertitel, neues Fenster „Über Ribbon Designer“ mit Knopf zum
  EUDEF-Portal, Hinweis in jedem Release-Text und in den PNG-Metadaten
- README als öffentliche Projektseite mit Download-Link, Screenshot und Beispielen
- Build-Nummer wird im Über-Fenster angezeigt

## Build 11 – 17.12.2026
- Symbol-Reiter: neue Auswahl „Anordnung“ – Einzeln, Gekreuzt oder Paar nebeneinander (wie bei Logistik);
  Waffen im Paar zeigen mit den Mündungen leicht nach oben außen
- Neu „Zweites Symbol“: die zweite Hälfte kann ein anderes Symbol sein, z. B. Scharfschützengewehr gekreuzt
  mit Sturmgewehr oder RPG neben MG
- Projekte mit dem früheren Schalter „Gekreuzt“ werden automatisch übernommen

## Build 10 – 17.12.2026
- Erstellt für die [EUDEF](https://portal.eudef.eu/): Hinweis mit Link im Programmkopf, im Fenstertitel, im Menü
  „Projekt“ und in den Metadaten jeder exportierten PNG-Datei
- Kranz, Symbol, Sterne und Text lassen sich direkt in der Vorschau mit der Maus verschieben
  (Element wird beim Überfahren markiert); dazu neue Felder „Versatz waagerecht/senkrecht“ für Kranz und Text
- Einträge per Ziehen umsortieren – in der Liste links und in der Ansicht „Ribbon-Leiste“
- Rückgängig/Wiederholen (Strg+Z / Strg+Y) sowie Strg+S, Strg+O, Strg+N, Strg+D (Kopieren), Strg+E (Export)
- Nachfrage beim Schließen und beim Öffnen/Neu, wenn ungespeicherte Änderungen vorhanden sind (● im Titel)
- Behoben: exportierte Bilder waren an manchen Stellen leicht durchsichtig (Webkante, Schatten von Text,
  rotem Kreuz und Auflagen) – alle Ribbons sind jetzt vollständig deckend
- Behoben: Fehler beim Export oder Speichern werden angezeigt statt still zu scheitern
- Projekte finden importierte Bilder auch nach dem Kopieren auf einen anderen PC (im Projektordner)
- Schneller: Vorschau zeichnet beim Ziehen/Regeln erst grob und dann scharf, fertige Ribbons werden
  zwischengespeichert (Leiste und Liste reagieren deutlich flotter)

## Build 9 – 17.12.2026
- Alle Entwürfe aus dem Chat „Sterne-Bilder mit Hintergrund“ sind jetzt als fertige Vorlagen dabei: 33 weitere
  Ribbons (u. a. 1–3 Sterne dunkel, 500 Stunden in allen Varianten, Ausbilder Stufe 1–5 (grün), Allrounder,
  Armad Spielfehler, Führung von Oben, One Man Army in allen Varianten, Sniper 1000 m, Spende, Teamkill
  Purple Heart und Schädel, Kampagne, You Shall Not Pass, Zauberer) – insgesamt 67 Vorlagen mit Stoff-Optik
- Lange Vorlagenliste im Menü wird in Spalten umbrochen
- Changelog eingeführt, Release-Beschreibungen kommen jetzt automatisch aus dieser Datei

## Build 8 – 17.12.2026
- Alle Symbole haben jetzt denselben Metallverlauf, dieselbe Kontur und denselben Schatten wie Kranz und Sterne

## Build 7 – 17.12.2026
- Sturmgewehr, Scharfschützengewehr, LMG und RPG als glatte Silhouetten ohne Rillen, Punkte oder Streifen

## Build 6 – 17.12.2026
- Sturmgewehr (M4-Stil), Scharfschützengewehr, LMG (Minimi-Stil) und RPG (RPG-7-Stil) nach Vorlagen neu gezeichnet
- Alle Waffen zeigen mit der Mündung nach rechts, standardmäßig etwas größer

## Build 5 – 17.12.2026
- Symbole als geprägtes Metall mit Tiefe statt flacher Fläche
- Waffen und Panzer detaillierter
- Totenköpfe: einzeln, mit Knochen, mit Gewehren, mit Messern, mit Schwingen (+ 3 Vorlagen)
- Stoffstruktur liegt nur noch auf dem Band, nicht mehr über Kranz, Sternen und Symbolen

## Build 4 – 17.12.2026
- Kranzformen: Eichenlaub (Schwingen/Rund), Lorbeer (Schwingen/Rund), Palmzweige
- Sterne „Unter dem Kranz“ überschneiden den Kranz nicht mehr
- Text-Hintergrund: Metallplatte Gold/Silber, Messing dunkel, Schwarz mit Goldrand, Schriftband Gold/Silber
- 18 Waffengattungs-Symbole (Scharfschütze, Schütze, MG, RPG, Panzer, Jet, Hubschrauber, Fallschirmjäger,
  Pionier, Fernmelder, Artillerie, Aufklärung, Drohne, Granate, Fadenkreuz, Kampfmesser, Logistik, Marine),
  optional „gekreuzt“; Metallwahl Gold/Silber/Bronze/Weiß
- 9 Vorlagen für Waffengattungen

## Build 3 – 17.12.2026
- Schleife statt farbigem Kästchen in der Mitte des Kranzes
- Sterne weichen dem Kranz automatisch aus
- Neuer Streifen-Editor: Balken anklicken, ziehen zum Verschieben, Kante ziehen für Breite, Doppelklick für Farbe,
  Schnellfarben und fertige Muster

## Build 2 – 17.12.2026
- Erste Windows-EXE als GitHub-Release zum direkten Download

## Build 1 – 17.12.2026
- Erster automatischer Windows-Build (nur als Artefakt)
- Stand v3.1: Windows-11-Oberfläche mit Hell/Dunkel, Stoff-Texturen (Seide, Grosgrain, Satin, Samt, Leinen,
  Köper, Glatt), Bild-Ribbons im Stil der Clan-Entwürfe, klassische Ordensbänder mit Sternen und Eichenlaub,
  34 fertige Entwürfe, PNG-Export einzeln und als Ribbon-Leiste
