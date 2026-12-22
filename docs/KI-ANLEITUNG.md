# KI-Entwurf: Anleitung

[🇬🇧 English](AI-GUIDE.md) · **🇩🇪 Deutsch** · [← zurück zur Übersicht](../README.md)

Du beschreibst ein Ribbon, die KI macht daraus bis zu drei Vorschläge. Was dir gefällt, übernimmst du und bearbeitest es
wie jedes andere Ribbon. Die KI läuft auf deinem eigenen PC: kostenlos, ohne Konto und nach der Einrichtung ohne Internet.

## 1. Einmalig einrichten
1. [RibbonDesigner.exe](../../../releases/latest/download/RibbonDesigner.exe) laden und starten.
2. Oben auf **„✨ KI-Entwurf“** klicken.
3. Modell auswählen:

   | Modell | Download | Geeignet für |
   |---|---|---|
   | **Groß** (Gemma 4 12B) | 6,7 GB | Grafikkarten ab 10 GB Speicher, z. B. RTX 4070. Beste Ergebnisse |
   | **Klein** (Gemma 4 E4B) | 4,2 GB | schwächere Grafikkarten oder PCs ohne Grafikkarte (dann mehrere Minuten je Vorschlag) |

4. Auf **„Laden und einrichten“** klicken und warten. Wird der Download unterbrochen, geht er beim nächsten Mal an
   derselben Stelle weiter.

![Einrichtung](ki_einrichten.png)

Die .exe selbst bleibt klein. Das Modell kommt von Hugging Face, einer öffentlichen Plattform für KI-Modelle, und liegt
danach auf deiner Festplatte. Bei einer neuen Programmversion lädst du normalerweise nur die .exe neu.

## 2. Ribbon entwerfen
1. Beschreiben, was du dir vorstellst.
2. **Art** wählen: Bild-Ribbon oder Ordensband.
3. **Stil** wählen:
   - **Gemischt**: Vorschlag 1 bleibt nah an den Vorlagen, Vorschlag 2 wandelt sie ab, Vorschlag 3 ist eine eigene Idee
   - **Nah an den Vorlagen**: passt zu den vorhandenen Ribbons
   - **Frei und kreativ**: eigene Farben und eigener Aufbau
4. Auf **„✨ Entwerfen“** klicken (oder Strg+Enter). Der erste Start dauert etwas länger.
5. Mit **„＋ Übernehmen“** kommt ein Vorschlag als neuer Eintrag in deine Liste. Dort kannst du alles anpassen und
   exportieren.

![Vorschläge](ki_entwurf.png)

## 3. Vorhandenes Ribbon ändern
1. Das Ribbon in der Liste auswählen.
2. Im KI-Fenster **„Aktuellen Eintrag ändern statt neu entwerfen“** anhaken.
3. Nur schreiben, was anders werden soll, z. B. „Kranz silbern und Rand schwarz“.

Das Ergebnis wird ein neuer Eintrag, dein Original bleibt erhalten. Fertige Bilder (PNG) kann die KI nicht ändern.

## Gute Beschreibungen
Je genauer, desto besser. Hilfreich sind **Anlass, Farben, Symbol, Anzahl der Sterne und Text**:
- „Sanitäter-Ribbon, rot-weiß, zwei Sterne“
- „Scharfschütze mit Abschuss über 1500 Meter, schwarz und gold, Text 1500 M“
- „Auszeichnung für den besten Hubschrauberpiloten des Jahres, dunkelblau, silberner Kranz“

Texte auf dem Ribbon dürfen höchstens 20 Zeichen lang sein.

## Was die KI nicht kann
- **Neue Symbole zeichnen.** Sie kombiniert, was es im Programm gibt: Streifen, Kranz, Sterne, Symbole und Text. Fehlt ein
  Motiv, steht meist „Nicht möglich“ beim Vorschlag. Ein eigenes Bild kannst du danach im Reiter „Symbol“ einfügen.
- **Immer alles richtig machen.** Passt ein Vorschlag nicht, klick noch einmal auf „Entwerfen“ oder beschreib es genauer.
  Das kleine Modell übersieht eher einmal einen Wunsch als das große.

## Fragen und Probleme
- **Verlassen meine Texte den PC?** Nein. Nur der Download braucht Internet.
- **Bremst die KI meine Spiele?** Nach 5 Minuten ohne Benutzung gibt sie den Grafikspeicher frei. Sofort frei wird er, wenn
  du den Ribbon Designer schließt.
- **Es ist sehr langsam.** Schließ Spiele und andere Programme, die die Grafikkarte nutzen, oder nimm das kleine Modell
  („KI-Modell …“).
- **„Die KI konnte nicht starten“.** Grafiktreiber aktualisieren und neu versuchen. Hilft das nicht, das kleine Modell
  probieren. Einzelheiten stehen in `server.log` im KI-Ordner.
- **Wo liegen die Dateien?** Unter `%LOCALAPPDATA%\RibbonDesigner\ki` (in die Adresszeile des Explorers einfügen).
- **Wie werde ich alles wieder los?** „KI-Modell …“ → „KI vom PC löschen“. Deine Ribbons bleiben erhalten.

Verwendet werden [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT-Lizenz) und
[Gemma 4](https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF) von Google (Apache-2.0-Lizenz).
