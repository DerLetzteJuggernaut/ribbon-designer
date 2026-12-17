"""Selbsttest auf dem Windows-Build-Rechner: Zwischenablage, Arma-Export, Sprache.
Ergebnisse erscheinen als Hinweise (Annotations) am Build."""
import os
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import arma_export as A  # noqa: E402
import badge_render as B  # noqa: E402
import clipboard as CB  # noqa: E402
import i18n  # noqa: E402

fails = 0


def check(name, fn):
    global fails
    try:
        print(f"::notice title=Selbsttest {name}::ok – {fn()}")
    except Exception as exc:  # noqa: BLE001
        fails += 1
        print(f"::warning title=Selbsttest {name}::FEHLER {exc!r} {traceback.format_exc()[-300:]}")


def clip():
    img = B.render_badge(B.presets()["Scharfschütze"], 1, only={"symbol"})
    data = {"kind": "elements", "symbols": [B.default_extra(0)]}
    assert CB._win_put(data, img), "OpenClipboard"
    back = CB._win_get_data()
    assert back == data, back
    from PIL import ImageGrab
    got = ImageGrab.grabclipboard()
    return f"Daten zurück, Bild {getattr(got, 'size', got)}"


def paa():
    d = tempfile.mkdtemp()
    root, done = A.export_arma3([("Test", B.render_badge(B.presets()["Stunden 1000"], 1))], d,
                                "Abzeichen / Insignia 256×256", "EUDEF", "EUDEF")
    img = A.read_paa(os.path.join(root, "data", done[0][2] + ".paa"))
    return f"{img.size}, ImageToPAA: {A.find_imagetopaa()}"


check("Zwischenablage", clip)
check("Arma-3-Export", paa)
check("Sprache", lambda: i18n.system_lang())
sys.exit(0)
