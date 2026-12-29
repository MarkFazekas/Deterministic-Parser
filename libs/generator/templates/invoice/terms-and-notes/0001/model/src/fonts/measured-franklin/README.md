# Measured Franklin

Stands in for WenQuanYi Zen Hei, a Chinese font in which the original prints everything, because the server that makes it has no other. It is [Libre Franklin](https://github.com/googlefonts/Libre-Franklin) 3.000 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/librefranklin) with the letter widths, the height of the capitals and the line height of the original's font, under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

WenQuanYi Zen Hei is free, but under the GPL 2. Its exception covers a document in which the font is embedded, not a repository or a program that holds the font file. No other free font has these widths. This is how far the letters and digits differ on average, before any change:

| Font               | Difference |
| ------------------ | ---------- |
| IBM Plex Sans KR   | 7.5%       |
| News Cycle         | 8.6%       |
| Source Sans 3      | 9.2%       |
| Public Sans        | 9.5%       |
| Nanum Gothic       | 10.1%      |
| Libre Franklin     | 11.4%      |
| Work Sans          | 13.9%      |
| M PLUS 1, 2 and 1p | 14.4%      |

Libre Franklin was chosen because its letters look most like the original's. At the same height as those, a letter is stretched by at most 12% and keeps the rest of the difference as space around it, which shows most at the 1. The file is the weight 410, which has as much ink as the original's letters.

The file holds Latin, punctuation and currency signs, without hinting and kerning. Other characters come from Arimo. To make it again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
fonttools varLib.instancer 'LibreFranklin[wght].ttf' wght=410 --output=franklin.ttf
pyftsubset franklin.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+2010-2044,U+20A0-20CF,U+2100-214F" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf wqy-zenhei.ttc measured-franklin.woff2
```

```python
import sys
import unicodedata

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HEIGHT = 0.925  # of the capitals of the original, as a share of those of Libre Franklin
source, model, output = sys.argv[1:]
font, original = TTFont(source, recalcTimestamp=False), TTFont(model, fontNumber=0)
scale = font["head"].unitsPerEm / original["head"].unitsPerEm
glyphs, widths, changed = font.getGlyphSet(), original.getBestCmap(), {}
for code, name in font.getBestCmap().items():
    base = code if code in widths else ord(unicodedata.normalize("NFKD", chr(code))[0])
    width = original["hmtx"][widths[base]][0] if base in widths else 0
    advance = font["hmtx"][name][0] * HEIGHT
    # A sign as wide as a Chinese one keeps the width that Libre Franklin gives it.
    if width >= original["head"].unitsPerEm:
        width = advance / scale
    if width and advance and name not in changed:
        target = round(width * scale)
        whole, pen = DecomposingRecordingPen(glyphs), TTGlyphPen(None)
        glyphs[name].draw(whole)
        stretch = min(max(target / advance, 0.88), 1.12)
        whole.replay(TransformPen(pen, (stretch * HEIGHT, 0, 0, HEIGHT, (target - advance * stretch) / 2, 0)))
        changed[name] = pen.glyph(), target
for name, (glyph, target) in changed.items():
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = target, getattr(glyph, "xMin", 0)
for table, field in (("hhea", "ascent"), ("hhea", "descent"), ("OS/2", "usWinAscent"), ("OS/2", "usWinDescent")):
    setattr(font[table], field, round(getattr(original[table], field) * scale))
font["hhea"].lineGap = 0
font["OS/2"].fsSelection &= ~(1 << 7)
family = "Measured Franklin"
for number, text in {1: family, 2: "Regular", 3: family, 4: family, 6: "MeasuredFranklin-Regular"}.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore ccmp fonttools getattr glyf googlefonts hhea hmtx instancer librefranklin locl mkmk nanum nfkd pyftsubset recalc setattr unicodedata unicodes wenquanyi wght zenhei -- names of tools, fonts, font files and font tables -->
