# Measured Sans

Stands in for Tahoma, in which the original prints the heading, the box with the dates, the parties and the table headers. It is DejaVu Sans Condensed 2.37 from [dejavu-fonts](https://github.com/dejavu-fonts/dejavu-fonts) with the letter widths and the line height of Tahoma 7.05, under the free licence in [LICENSE.txt](LICENSE.txt). That licence allows changed files as long as they do not carry the names Bitstream, Vera, Tavmjong Bah or Arev, and selling them as part of a larger program, but not by themselves.

No free font has these widths under a licence that suits this repository:

| Font                         | Largest difference in the texts of the original | Why not                                      |
| ---------------------------- | ----------------------------------------------- | -------------------------------------------- |
| Tahoma of Wine               | 0.1%                                            | LGPL without an exception for embedded fonts |
| DejaVu Sans Condensed        | 5.1%                                            | Too wide, but the letters are the most alike |
| Open Sans, Noto Sans (width) | 6.4% or more at every width                     | Digits and capitals differ in different ways |

A letter is stretched by at most 5% and keeps the rest of the difference as space around it, which only shows at the capital I. The files hold the same characters as [DejaVu Sans of Digistore24](../../../../../../digistore24/0001/model/src/fonts/dejavu-sans/README.md), without hinting and kerning. To make them again, run `pyftsubset` as described there on `DejaVuSansCondensed.ttf` and `DejaVuSansCondensed-Bold.ttf`, but into TTF files without `--flavor`, and then this script with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
python make.py subset-regular.ttf tahoma.ttf Regular measured-sans-regular.woff2
python make.py subset-bold.ttf tahomabd.ttf Bold measured-sans-bold.woff2
```

```python
import sys

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

source, model, style, output = sys.argv[1:]
font, original = TTFont(source, recalcTimestamp=False), TTFont(model)
scale = font["head"].unitsPerEm / original["head"].unitsPerEm
glyphs, widths, changed = font.getGlyphSet(), original.getBestCmap(), {}
for code, name in font.getBestCmap().items():
    advance = font["hmtx"][name][0]
    if code in widths and advance and name not in changed:
        target = round(original["hmtx"][widths[code]][0] * scale)
        whole, pen = DecomposingRecordingPen(glyphs), TTGlyphPen(None)
        glyphs[name].draw(whole)
        stretch = min(max(target / advance, 0.95), 1.05)
        whole.replay(TransformPen(pen, (stretch, 0, 0, 1, (target - advance * stretch) / 2, 0)))
        changed[name] = pen.glyph(), target
for name, (glyph, target) in changed.items():
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = target, getattr(glyph, "xMin", 0)
for table, field in (("hhea", "ascent"), ("hhea", "descent"), ("hhea", "lineGap"), ("OS/2", "usWinAscent"), ("OS/2", "usWinDescent")):
    setattr(font[table], field, round(getattr(original[table], field) * scale))
font["OS/2"].fsSelection &= ~(1 << 7)
family = "Measured Sans"
for number, text in {1: family, 2: style, 3: f"{family} {style}", 4: f"{family} {style}", 6: f"MeasuredSans-{style}"}.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (16, 17, 18):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore bitstream fonttools getattr glyf hhea hmtx pyftsubset recalc setattr tahomabd -- names of tools, font files, font tables and the makers of the font -->
