# Measured Grotesque

Stands in for the font of the payment provider, which belongs to the provider alone. It is [Figtree](https://github.com/erikdkennedy/figtree) 2.002 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/figtree) with the letter widths of the original's font, under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

No free font has these widths. Of 23 similar ones, the letters of these differ least on average, and lines would break elsewhere with each of them:

| Font              | Regular | Bold |
| ----------------- | ------- | ---- |
| Gantari           | 4.8%    | 4.4% |
| Schibsted Grotesk | 5.2%    | 3.3% |
| Figtree           | 5.2%    | 4.2% |
| Reddit Sans       | 5.2%    | 5.7% |
| DM Sans           | 5.2%    | 6.1% |

Figtree was chosen because its letters look most like the original's. A letter is stretched by at most 10% and keeps the rest of the difference as space around it. The widths in the script were measured in PDFs that a browser printed; a letter that none of them contains keeps its own width. The regular file is the weight 500 of Figtree, which has as much ink as the original's regular letters.

The files hold Latin, punctuation and currency signs, with kerning and without hinting. Other characters come from Arimo. To make them again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli, with 500 and `Regular`, and with 700 and `Bold`:

```sh
fonttools varLib.instancer 'Figtree[wght].ttf' wght=500 --output=figtree.ttf
pyftsubset figtree.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+2010-2044,U+20A0-20CF,U+2100-214F" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf Regular measured-grotesque-regular.woff2
```

```python
import sys
import unicodedata

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

WIDTHS = {
    "Regular": """
        space 252 $ 562 € 562 & 668 + 585 , 255 - 400 . 235 / 379 : 235 ? 517 @ 827
        0 611 1 403 2 574 3 581 4 596 5 571 6 607 7 494 8 595 9 606
        A 697 B 640 C 756 D 724 E 587 F 569 G 784 H 715 I 279 J 486 K 605 L 534 M 889
        N 749 O 806 P 602 Q 806 R 619 S 611 T 545 U 688 V 668 W 930 X 630 Y 594 Z 578
        a 557 b 630 c 584 d 629 e 588 f 301 g 631 h 590 i 247 j 248 k 521 l 255 m 927
        n 590 o 611 p 628 q 628 r 339 s 503 t 322 u 585 v 535 w 809 x 517 y 534 z 496
    """,
    "Bold": """
        space 231 $ 562 € 562 , 288 - 417
        0 638 1 430 2 611 3 611 4 646 5 611 6 629 7 542 8 619 9 629
        D 739 E 595 R 655 S 631 U 708
    """,
}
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
        stretch = min(max(target / advance, 0.9), 1.1)
        whole.replay(TransformPen(pen, (stretch, 0, 0, 1, (target - advance * stretch) / 2, 0)))
        changed[name] = pen.glyph(), target
for name, (glyph, target) in changed.items():
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = target, getattr(glyph, "xMin", 0)
family = "Measured Grotesque"
for number, text in {1: family, 2: style, 3: f"{family} {style}", 4: f"{family} {style}", 6: f"MeasuredGrotesque-{style}"}.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore ccmp erikdkennedy figtree fonttools gantari getattr glyf grotesk hmtx instancer kern locl mkmk nfkd pyftsubset recalc schibsted unicodedata unicodes wght -- names of tools, fonts, font files and font tables -->
