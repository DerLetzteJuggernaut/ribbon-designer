# ★ Ribbon Designer

**🇬🇧 English** · [🇩🇪 Deutsch](README.md)

> **Originally developed for the [EUDEF](https://portal.eudef.eu/)** by **sir_calcifer** (Discord) – come and visit
> **[portal.eudef.eu](https://portal.eudef.eu/)**!

Windows program for designing service ribbons and picture ribbons for clans, units and communities
(e.g. Arma 3) – with wreaths, stars, branch-of-service symbols, metal plates and fabric textures.
Export as PNG for your website, forum or Discord – and directly **for Arma 3, Arma Reforger and Arma 4**.
The interface is available in **English and German**.

**[⬇ Download the latest version (RibbonDesigner.exe)](../../releases/latest/download/RibbonDesigner.exe)**
– no installation needed. All changes are listed in the [changelog](CHANGELOG.md).

![Ribbon Designer](docs/screenshot.png)

![Examples](docs/beispiele.png)

## Getting started
**Easiest way:** download `RibbonDesigner.exe` from the [releases](../../releases/latest) and double-click it.
On first start Windows SmartScreen may warn you: “More info” → “Run anyway”.
Switch the language in the top right corner (🌐) – the choice is remembered. On first start the program
follows your Windows language.

**From source:**
1. Install Python 3 for Windows: https://www.python.org/downloads/
   (tick **“Add python.exe to PATH”** during installation)
2. Double-click `start.bat`. On first start Pillow and sv-ttk (modern theme) are installed automatically.

## Build your own .exe
Double-click `build_exe.bat`. Afterwards `dist\RibbonDesigner.exe` is ready (templates included)
and can be shared without Python.

## Interface
- Modern Windows 11 look (sv-ttk) with a **light/dark** switch in the top right corner (remembered)
- Entries with thumbnails on the left, the large preview in the middle, settings in tabs below
- Without sv-ttk the program starts in the regular Windows look

## Textures
Available for picture ribbons and service ribbons (“Texture” tab), with a strength slider:
silk (fine ribs), grosgrain (coarse ribs), satin (smooth with shine), velvet (soft, matt),
linen (cross weave), twill (diagonal), smooth. Service ribbons also offer “Standard”.

## Editing stripes
Stripes are shown as a bar: click = select, drag = move, drag an edge = change width,
double-click = colour. Plus quick colours, “＋ Left/Right”, “Equal width” and ready-made patterns.

## With the mouse
- Grab wreath, symbol, stars and text right in the preview and move them
- **Rotate**: click an element and turn it with the round ⟳ handle (Shift = 15° steps) or use the
  mouse wheel over the element (5° per notch, Shift = 1°); there is also a “Rotation (°)” field
- **Several elements**: Ctrl+click selects several (Ctrl+A = all, Esc = none) – they move together
  and rotate around their common centre
- **As many symbols as you like**: add extra symbols one by one in the “More symbols” tab – each with its
  own type, colour, size, position and rotation
- **Ctrl+C / Ctrl+V**: copy and paste symbols, wreath, stars, text or whole entries – also as an image into
  other programs, and paste images from other programs (browser, screenshot, Explorer) as a symbol
- **Mirror**: flip symbols horizontally or vertically – with the switch, right-click or the H / V key
- **Del** removes the selection, **right-click** opens a menu
- Drag entries in the list or in the “Ribbon rack” view to another position
- Ctrl+Z / Ctrl+Y = undo / redo, Ctrl+S = save, Ctrl+D = duplicate, Ctrl+E = export

## Three kinds of entries
- **Picture ribbon** (440×152, export up to 1320×456) in the style of the clan designs:
  - Base made of stripes (vertical or horizontal, mirrorable), ray/gradient effects, vignette
  - Side edges in any colour, black and golden line, gold bars top/bottom
  - Wreath with bow in 5 shapes: oak leaves (swept/round), laurel (swept/round), palm fronds –
    in gold, silver, bronze or white, adjustable size and position
  - Stars avoid the wreath automatically (they get smaller or move up when needed)
  - Stars: row, “1 top, 2 bottom”, left and right, circle (European stars), below the wreath
  - Symbol: red cross, large star, oak leaf cluster, **branches of service** (sniper, rifleman, machine gunner,
    anti-tank/RPG, tank, jet, helicopter, paratrooper, engineer, signals, artillery, recon, drone, grenade,
    crosshair, combat knife, logistics, navy) and **skulls** (plain, with bones, rifles, knives or wings) as
    embossed metal – single, crossed or as a pair, also with a different second symbol –
    or a **custom image** (PNG, optionally tinted gold/silver)
  - Text (e.g. “TK” left and right, “1000 M”), colour, size, position, background: metal plate
    (gold, silver, dark brass), black with gold rim or scroll banner
- **Service ribbon**: classic ribbon bar made of stripes with star/oak leaf devices and a frame – plus everything
  the picture ribbon offers (wreath, stars, symbols, extra symbols, text, rotating, mirroring, copying)
- **Image**: a finished PNG, e.g. the 48 designs in the `vorlagen` folder

## Templates
“Templates” menu:
- *Picture ribbons (editable)*: campaign, teamkill, hours 100–2000, combat medic (0/1/2 stars),
  outstanding service, instructor level 1–5, an ornate empty frame
- *Picture ribbons (editable)* also: branches of service (infantry, sniper, anti-tank, tank crew, pilot,
  helicopter pilot, engineer, paratrooper) and skull variants
- *Finished designs (images)*: 48 finished EUDEF ribbons with fabric look
- *Service ribbons*: four example ribbon bars

## AI design (runs on your own PC)
“✨ AI design” button: describe a ribbon (e.g. “Medic ribbon, red and white, two stars”), look at up to three suggestions
and add one as a normal editable entry. You can change existing ribbons the same way.

**[➜ Guide: set up and use the AI](docs/AI-GUIDE.md)**

![AI design (German interface)](docs/ki_entwurf.png)

The language model (4.2 or 6.7 GB) is downloaded once, only if you want it. After that the AI is free and works without
internet; descriptions and ribbons stay on your PC.

## Award certificates
Menu “✒ Extras” → “Award certificate …”: choose a ribbon, enter rank, name, text and date, done. Add your clan logo and pick
portrait or landscape, one of twelve papers (e.g. parchment, marble, leather; the texture can be applied to the gold too), frame colour, seal and fonts. Save as PNG (Discord, website)
or as an A4 PDF at 300 dpi for printing. The program remembers clan, logo, text and design.

![Award certificate](docs/urkunde.png)

![Papers](docs/papiere.jpg)

## Series generator
Menu “✒ Extras” → “Series from current entry …”: turns one ribbon into up to 12 levels. Stars, metal (bronze → silver → gold),
text (e.g. 100, 200, 300) or accent lines change with each level, also in combination.

![Series generator](docs/serie.png)

## Fonts
The “Text” tab offers eight bundled fonts (certificate signatures: eleven handwriting fonts); “All fonts …” also lists every font installed on your PC. If a font is missing on
another PC, the standard font is used there. The bundled fonts have their own free licences, see
[schriften/LIZENZEN.txt](schriften/LIZENZEN.txt).

## Rack and export
- Order in the list = rank; an incomplete row sits centred on top; ribbons per row adjustable
- All kinds can be mixed in one rack
- Export: current entry, all separately, the whole rack (PNG, transparent background)
- Save/open projects as `.ribbons.json` (compatible between English and German)

## For Arma 3, Arma Reforger and Arma 4
“Export” menu → “For Arma 3 / Arma Reforger / Arma 4 …” (current entry, all or the whole rack):
- **Arma 3**: ready-to-use `.paa` textures (DXT5 with transparency, power-of-two sizes) – the Ribbon Designer
  creates them itself, or via the official ImageToPAA if Arma 3 Tools are installed.
  Plus `config.cpp` (mod with every ribbon as a unit insignia / `CfgUnitInsignia`, pack it with Addon Builder),
  `description.ext` for single missions and optionally `squad.xml` with a squad logo.
  Formats: insignia 256×256 or 128×128, squad logo 256×256, textures 512×256 and 1024×512
- **Arma Reforger / Arma 4 (Enfusion)**: `.tif` and `.png` at power-of-two size with transparency; the
  Workbench turns them into `.edds` via “Register and Import”. Arma 4 is expected in 2027 and, like
  Reforger, runs on the Enfusion engine.
- Each target folder contains a `README.txt` with step-by-step instructions

## Use and rights
The program is free to use, and the ribbons you create with it are yours. The source code is protected by
copyright and may not be modified or redistributed without permission – see [LICENSE](LICENSE). Ribbon
Designer is an unofficial fan tool and is not affiliated with Bohemia Interactive; “Arma” is a trademark of
Bohemia Interactive a.s.

---

**Ribbon Designer – originally developed for the [EUDEF](https://portal.eudef.eu/).**
Created by **sir_calcifer** (Discord). © 2026 sir_calcifer. All rights reserved.
If you like the tool, visit the EUDEF at [portal.eudef.eu](https://portal.eudef.eu/).
