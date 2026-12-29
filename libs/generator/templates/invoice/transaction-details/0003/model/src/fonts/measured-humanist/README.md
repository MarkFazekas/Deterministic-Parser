# Measured Humanist

Stands in for the font of the payment provider, which belongs to the provider alone. It is [Merriweather Sans](https://github.com/SorkinType/Merriweather-Sans) 2.001 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/merriweathersans) with the letter widths of the original's font, under the SIL Open Font License in [OFL.txt](OFL.txt). The licence reserves the name Merriweather, so the changed files have another one.

No free font has these widths. Of 35 similar ones, Merriweather Sans has the small letters that differ least, 3.3% on average, and it looks much like the original; still, lines would break elsewhere with it. All its letters are made smaller, to 90.7%, which gives them the height of the original's. Then each is stretched by at most 10% and keeps the rest of the difference as space around it. The widths in the script were measured in PDFs that a browser printed; a letter that none of them contains keeps its own width.

The regular file is the weight 430, which has as much ink as the original's letters. The title file is the lightest weight, 300, and holds only the letters of "Transaction details"; the original's is lighter still. The bold texts of the original are thickened regular letters, which the browser makes here too.

The regular file holds Latin, punctuation and currency signs, with kerning and without hinting. Other characters come from Arimo. To make both again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
fonttools varLib.instancer 'MerriweatherSans[wght].ttf' wght=430 --output=regular.ttf
pyftsubset regular.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+2010-2044,U+20A0-20CF,U+2100-214F" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf Regular measured-humanist-regular.woff2
fonttools varLib.instancer 'MerriweatherSans[wght].ttf' wght=300 --output=title.ttf
pyftsubset title.ttf --output-file=subset.ttf --text="Transaction details" \
  --layout-features=kern --no-hinting --name-IDs="*"
python make.py subset.ttf Title measured-humanist-title.woff2
```

```python
import sys
import unicodedata

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

WIDTHS = {
    "Regular": """
        space 250 # 716 $ 512 £ 595 & 655 ( 407 ) 407 , 210 - 397 . 244 / 416 : 244 ? 474 @ 983 | 313
        0 624 1 403 2 540 3 535 4 579 5 521 6 573 7 524 8 573 9 573
        A 697 B 626 C 609 D 722 E 592 F 549 G 663 H 764 I 282 J 321 K 650 L 565 M 873
        N 742 O 748 P 616 Q 748 R 660 S 555 T 664 U 714 V 694 W 905 X 703 Y 685
        a 508 b 580 c 453 d 581 e 520 f 341 g 523 h 588 i 255 j 255 k 557 l 255 m 896
        n 588 o 558 p 581 q 581 r 394 s 449 t 415 u 579 v 519 w 739 x 522 y 521 z 489
    """,
    "Title": "space 243 T 603 a 483 c 455 d 563 e 504 i 233 l 233 n 571 o 541 r 365 s 432 t 392",
}
source, style, output = sys.argv[1:]
font = TTFont(source, recalcTimestamp=False)
# The letters of the original are smaller at the same type size.
units = font["head"].unitsPerEm
scale_upem(font, round(units * 0.907))
font["head"].unitsPerEm = units
words = WIDTHS[style].split()
widths = {" " if name == "space" else name: int(width) for name, width in zip(words[::2], words[1::2])}
glyphs, changed = font.getGlyphSet(), {}
for code, name in font.getBestCmap().items():
    base = unicodedata.normalize("NFKD", chr(code))[0]
    advance = font["hmtx"][name][0]
    if base in widths and advance and name not in changed:
        target = round(widths[base] * units / 1000)
        whole, pen = DecomposingRecordingPen(glyphs), TTGlyphPen(None)
        glyphs[name].draw(whole)
        stretch = min(max(target / advance, 0.9), 1.1)
        whole.replay(TransformPen(pen, (stretch, 0, 0, 1, (target - advance * stretch) / 2, 0)))
        changed[name] = pen.glyph(), target
for name, (glyph, target) in changed.items():
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = target, getattr(glyph, "xMin", 0)
# The original stands lower in its line.
for table, ascent, descent in (("hhea", "ascent", "descent"), ("OS/2", "sTypoAscender", "sTypoDescender")):
    for edge in (ascent, descent):
        setattr(font[table], edge, getattr(font[table], edge) + round(units * 0.06))
family = "Measured Humanist" if style == "Regular" else "Measured Humanist Title"
names = {1: family, 2: "Regular", 3: family, 4: family, 6: family.replace(" ", "")}
for number, text in names.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (7, 16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore ccmp fonttools getattr glyf hhea hmtx instancer kern locl merriweathersans mkmk nfkd pyftsubset recalc setattr unicodedata unicodes upem wght -- names of tools, fonts, font files and font tables -->
