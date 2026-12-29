# Invoice Sans

The font of everything but the title. It is Source Sans Pro, the font of the originals, under another name: its licence reserves the name "Source" for unchanged files, and these are reduced to some of the characters. The letters are 2.045 and the italic ones 1.095, from [adobe-fonts/source-sans](https://github.com/adobe-fonts/source-sans/tree/2.045R-ro/1.095R-it), under the SIL Open Font License in [OFL.txt](OFL.txt). The widths are those of the originals.

The italic and the light letters have family names of their own, because a template knows no slanted style and no weight below 400.

To make a file again with [fonttools](https://github.com/fonttools/fonttools) and brotli, here the regular one. The others are `Bold` with "Invoice Sans" and `Bold`, `It` with "Invoice Sans Italic" and `Regular`, and `Light` with "Invoice Sans Light" and `Regular`:

```sh
pyftsubset SourceSansPro-Regular.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf "Invoice Sans" Regular invoice-sans-regular.woff2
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
