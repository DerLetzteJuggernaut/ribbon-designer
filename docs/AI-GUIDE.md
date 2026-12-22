# AI design: guide

**🇬🇧 English** · [🇩🇪 Deutsch](KI-ANLEITUNG.md) · [← back to the overview](../README.en.md)

You describe a ribbon and the AI turns it into up to three suggestions. Add the one you like and edit it like any other
ribbon. The AI runs on your own PC: free, without an account and, once set up, without internet.

## 1. Set up once
1. Download and start [RibbonDesigner.exe](../../../releases/latest/download/RibbonDesigner.exe).
2. Click **“✨ AI design”** at the top.
3. Choose a model:

   | Model | Download | Suitable for |
   |---|---|---|
   | **Large** (Gemma 4 12B) | 6.7 GB | graphics cards with 10 GB of memory or more, e.g. RTX 4070. Best results |
   | **Small** (Gemma 4 E4B) | 4.2 GB | weaker graphics cards, or PCs without one (then several minutes per suggestion) |

4. Click **“Download and set up”** and wait. An interrupted download continues where it stopped.

![Setup (German interface)](ki_einrichten.png)

The .exe itself stays small. The model comes from Hugging Face, a public platform for AI models, and is then stored on your
disk. For a new program version you normally only download the .exe again.

## 2. Design a ribbon
1. Describe what you have in mind.
2. Choose the **type**: picture ribbon or service ribbon.
3. Choose the **style**:
   - **Mixed**: suggestion 1 stays close to the templates, 2 varies them, 3 is an idea of its own
   - **Close to the templates**: matches the existing ribbons
   - **Free and creative**: its own colours and layout
4. Click **“✨ Design”** (or press Ctrl+Enter). The first start takes a little longer.
5. **“＋ Use this”** adds a suggestion to your list as a new entry, where you can adjust and export it.

![Suggestions (German interface)](ki_entwurf.png)

## 3. Change an existing ribbon
1. Select the ribbon in the list.
2. Tick **“Change the current entry instead of starting fresh”** in the AI window.
3. Write only what should change, e.g. “silver wreath and black edge”.

The result is a new entry and your original is kept. The AI cannot change finished images (PNG).

## Good descriptions
The more precise, the better. It helps to name the **occasion, colours, symbol, number of stars and text**:
- “Medic ribbon, red and white, two stars”
- “Sniper with a kill beyond 1500 metres, black and gold, text 1500 M”
- “Award for the best helicopter pilot of the year, dark blue, silver wreath”

Text on the ribbon can be up to 20 characters long.

## What the AI cannot do
- **Draw new symbols.** It combines what the program offers: stripes, wreath, stars, symbols and text. If a motif is missing,
  the suggestion usually says “Not possible”. You can add your own image afterwards in the “Symbol” tab.
- **Always get everything right.** If a suggestion does not fit, click “Design” again or describe it more precisely. The
  small model is more likely to miss a request than the large one.

## Questions and problems
- **Do my texts leave the PC?** No. Only the download needs the internet.
- **Does the AI slow down my games?** After 5 minutes without use it frees the graphics memory. Closing the Ribbon Designer
  frees it immediately.
- **It is very slow.** Close games and other programs that use the graphics card, or use the small model (“AI model …”).
- **“The AI could not start”.** Update your graphics driver and try again. If that does not help, try the small model.
  Details are in `server.log` in the AI folder.
- **Where are the files?** In `%LOCALAPPDATA%\RibbonDesigner\ki` (paste it into the Explorer address bar).
- **How do I remove everything?** “AI model …” → “Delete the AI from this PC”. Your ribbons are kept.

Uses [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT licence) and
[Gemma 4](https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF) by Google (Apache 2.0 licence).
