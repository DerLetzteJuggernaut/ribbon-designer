"""Schreibt notes.md mit dem Changelog-Abschnitt des aktuellen Builds (für die GitHub-Release-Beschreibung)."""
import re
import sys

n = sys.argv[1]
text = open("CHANGELOG.md", encoding="utf-8").read()
m = re.search(r"^## Version " + re.escape(n) + r"\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
notes = m.group(1).strip() if m else ""
notes += ("\n\n---\n**Ursprünglich entwickelt für die [EUDEF](https://portal.eudef.eu/).** "
          "© 2026 sir_calcifer · Erstellt von sir_calcifer (Discord)\n\nFertige Windows-EXE: herunterladen und doppelklicken, keine Installation nötig. "
          "Beim ersten Start kann Windows SmartScreen warnen: „Weitere Informationen“ → „Trotzdem ausführen“.\n")
open("notes.md", "w", encoding="utf-8").write(notes.strip() + "\n")
