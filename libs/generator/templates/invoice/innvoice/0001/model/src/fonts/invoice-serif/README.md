# Invoice Serif

The font of the titles, the labels, the notes of the items and the bottom of the page. It is Lora, the font of the originals, under another name: its licence reserves the name "Lora" for unchanged files, and these are reduced to some of the characters. Version 1.014, which the originals embed, from the [first commit of google/fonts](https://github.com/google/fonts/tree/90abd17b4f/ofl/lora), under the SIL Open Font License in [OFL.txt](OFL.txt). The widths are those of the originals.

The italic letters have a family name of their own, because a template knows no slanted style.

To make a file again with [fonttools](https://github.com/fonttools/fonttools) and brotli, here the regular one. The others are `Bold` with "Invoice Serif" and `Bold`, and `Italic` with "Invoice Serif Italic" and `Regular`:

```sh
pyftsubset Lora-Regular.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf "Invoice Serif" Regular invoice-serif-regular.woff2
```

```python
import sys

from fontTools.ttLib import TTFont

source, family, style, output = sys.argv[1:]
font = TTFont(source, recalcTimestamp=False)
names = {1: family, 2: style, 3: f"{family} {style}", 4: f"{family} {style}", 6: f"{family}-{style}".replace(" ", "")}
for number, text in names.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (7, 16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore ccmp fonttools locl mkmk pyftsubset recalc unicodes -- names of tools and font features -->
