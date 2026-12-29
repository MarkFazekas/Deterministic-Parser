# Measured Geometric

Stands in for the font of LinkedIn, which belongs to that company alone. It is [Jost](https://github.com/indestructible-type/Jost) 3.710 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/jost) with the letter widths of the original's font, under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

No free font has these widths. This is how far the letters and digits of some similar ones differ on average, in the weight nearest to the original's, before any change:

| Font           | Regular | Semibold |
| -------------- | ------- | -------- |
| Afacad         | 7.2%    | 7.7%     |
| Jost           | 7.5%    | 7.5%     |
| Didact Gothic  | 7.9%    | 6.4%     |
| League Spartan | 7.9%    | 6.5%     |
| Urbanist       | 11.3%   | 9.3%     |
| Questrial      | 12.4%   | 8.1%     |
| Outfit         | 13.2%   | 9.7%     |
| Albert Sans    | 15.0%   | 11.1%    |

Jost was chosen because it also has the original's height of the capitals and the round "a" without a roof. A letter is stretched by at most 12% and keeps the rest of the difference as space around it. The widths in the script were measured in originals; a letter that none of them contains keeps its own width.

There are three files. Each is the weight of Jost that has as much ink as the original's letters. The bold one has the widths of the regular one, because the original prints the name of the issuer in regular letters with a thick outline.

The files hold Latin, punctuation and currency signs, without hinting and kerning. Jost has no arrow, so the script draws the one to the right. It also draws a wider J, because that of Jost would leave a gap in the word. Other characters come from Arimo. To make them again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli, with 325 and `Regular`, 470 and `Semibold`, and 485 and `Bold`:

```sh
fonttools varLib.instancer 'Jost[wght].ttf' wght=325 --output=jost.ttf
pyftsubset jost.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+2010-2044,U+20A0-20CF,U+2100-214F" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf Regular measured-geometric-regular.woff2
```

```python
import sys
import unicodedata

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

REGULAR = """
    space 203 " 329 % 692 & 607 ( 272 ) 271 * 376 , 201 - 275 . 197 / 350 : 218 ? 445 @ 919 ‘ 194
    0 544 1 409 2 506 3 514 4 521 5 513 6 524 7 464 8 552 9 523
    A 585 C 745 D 656 E 555 F 525 H 625 I 206 J 525 K 555 L 454 M 786 P 518 R 561 S 491 T 518
    U 615 V 585 W 917 Y 623
    a 541 b 541 c 474 d 541 e 504 f 245 g 540 h 487 i 205 j 211 k 427 l 185 m 782
    n 487 o 516 p 541 q 541 r 279 s 367 t 266 u 484 v 434 w 669 x 409 y 432 z 390
"""
SEMIBOLD = """
    space 186 % 706 0 566
    A 607 B 554 C 737 D 670 E 581 F 554 I 230 M 794 N 648 P 544 Q 789 R 589 S 520 T 551 V 609
    a 556 b 556 c 474 d 556 e 510 f 289 g 555 h 511 i 236 l 211 m 805
    n 511 o 533 p 556 q 556 r 320 s 398 t 306 u 505 v 465 x 444 y 467
"""
WIDTHS = {"Regular": REGULAR, "Semibold": SEMIBOLD, "Bold": REGULAR}
source, style, output = sys.argv[1:]
font = TTFont(source, recalcTimestamp=False)
words = WIDTHS[style].split()
widths = {" " if name == "space" else name: int(width) for name, width in zip(words[::2], words[1::2])}
scale = font["head"].unitsPerEm / 1000
glyphs, changed = font.getGlyphSet(), {}
for code, name in font.getBestCmap().items():
    base = unicodedata.normalize("NFKD", chr(code))[0]
    advance = font["hmtx"][name][0]
    if base in widths and advance and name not in changed:
        target = round(widths[base] * scale)
        whole, pen = DecomposingRecordingPen(glyphs), TTGlyphPen(None)
        glyphs[name].draw(whole)
        stretch = min(max(target / advance, 0.88), 1.12)
        whole.replay(TransformPen(pen, (stretch, 0, 0, 1, (target - advance * stretch) / 2, 0)))
        changed[name] = pen.glyph(), target
for name, (glyph, target) in changed.items():
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = target, getattr(glyph, "xMin", 0)
if "J" in widths:
    # The J of Jost is half as wide and ends below the line. This one is a stem and a half circle.
    bounds = BoundsPen(glyphs)
    glyphs["I"].draw(bounds)
    outer, inner = 217, 217 - (bounds.bounds[2] - bounds.bounds[0])
    letter = TTGlyphPen(None)
    letter.moveTo((240 + outer, 700))
    letter.lineTo((240 + outer, 205))
    bend = 0.414
    letter.qCurveTo((240 + outer, 205 - bend * outer), (240 + bend * outer, 205 - outer), (240, 205 - outer))
    letter.qCurveTo((240 - bend * outer, 205 - outer), (240 - outer, 205 - bend * outer), (240 - outer, 205))
    letter.lineTo((240 - inner, 205))
    letter.qCurveTo((240 - inner, 205 - bend * inner), (240 - bend * inner, 205 - inner), (240, 205 - inner))
    letter.qCurveTo((240 + bend * inner, 205 - inner), (240 + inner, 205 - bend * inner), (240 + inner, 205))
    letter.lineTo((240 + inner, 700))
    letter.closePath()
    font["glyf"]["J"] = letter.glyph()
    font["glyf"]["J"].recalcBounds(font["glyf"])
    font["hmtx"]["J"] = widths["J"], font["glyf"]["J"].xMin
arrow = TTGlyphPen(None)
points = [(60, 205), (418, 205), (290, 77), (328, 38), (516, 230), (328, 422), (290, 383), (418, 255), (60, 255)]
arrow.moveTo(points[0])
for point in points[1:]:
    arrow.lineTo(point)
arrow.closePath()
font.setGlyphOrder([*font.getGlyphOrder(), "arrowright"])
font["glyf"]["arrowright"], font["hmtx"]["arrowright"] = arrow.glyph(), (542, 60)
for table in font["cmap"].tables:
    table.cmap[0x2192] = "arrowright"
family = "Measured Geometric"
for number, text in {1: family, 2: style, 3: f"{family} {style}", 4: f"{family} {style}", 6: f"MeasuredGeometric-{style}"}.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore afacad arrowright ccmp didact fonttools getattr glyf hmtx instancer jost locl mkmk nfkd pyftsubset questrial recalc unicodedata unicodes urbanist wght -- names of tools, fonts, font files and font tables -->
