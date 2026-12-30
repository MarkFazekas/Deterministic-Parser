# Measured Friendly

Stands in for the font of the originals, which belongs to the telephone company alone. It is [Figtree](https://github.com/erikdkennedy/figtree) 2.002 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/figtree) with the letter widths of the original's font, under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

No free font has these widths. Of 29 similar ones, these are the nearest. The table says how far their letters and digits differ on average, each in the weight whose stems are as thick as the original's, before any change:

| Font           | Light | Regular | Bold |
| -------------- | ----- | ------- | ---- |
| DM Sans        | 6.2%  | 6.9%    | 8.6% |
| Nunito Sans    | 6.9%  | 6.7%    | 7.0% |
| Mulish         | 7.1%  | 6.7%    | 6.7% |
| Hanken Grotesk | 7.1%  | 7.2%    | 8.0% |
| Figtree        | 7.6%  | 7.2%    | 7.5% |

Figtree was chosen because its letters look the most alike: it has the same heights of small letters and capitals, an "a" with a roof, and an "l" and a "j" without a hook at the end. A letter is stretched by at most 12% and keeps the rest of the difference as space around it.

The three files are the weights 400, 600 and 750 of Figtree, for the light, the regular and the bold letters of the original. They hold Latin, punctuation and currency signs, without hinting and kerning. To make them again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli, with 400 and `Regular`, 600 and `Semibold`, and 750 and `Bold`:

```sh
fonttools varLib.instancer 'Figtree[wght].ttf' wght=400 --output=figtree.ttf
pyftsubset figtree.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+2010-2044,U+20A0-20CF,U+2100-214F" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf Regular measured-friendly-regular.woff2
```

```python
import sys
import unicodedata

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

REGULAR = """
    space 270 ! 222 " 338 # 672 $ 566 % 757 & 631 ' 178 ( 310 ) 310 * 374 + 478 , 192 - 358 . 206 / 397
    0 626 1 626 2 626 3 626 4 626 5 626 6 626 7 626 8 626 9 626 : 206 ; 205 ? 438 @ 768
    A 624 B 628 C 637 D 660 E 531 F 527 G 701 H 684 I 268 J 527 K 602 L 507 M 822 N 699 O 758 P 578 Q 758
    R 607 S 519 T 546 U 639 V 606 W 851 X 576 Y 574 Z 532
    a 544 b 618 c 496 d 618 e 539 f 340 g 605 h 568 i 236 j 238 k 497 l 234 m 798 n 558 o 580 p 618 q 618
    r 392 s 447 t 346 u 533 v 498 w 739 x 448 y 517 z 467 ’ 190 “ 350 ” 350 € 717
"""
SEMIBOLD = """
    space 266 ! 239 " 380 # 707 $ 591 % 823 & 648 ' 195 ( 340 ) 340 * 384 + 491 , 215 - 354 . 224 / 399
    0 658 1 658 2 658 3 658 4 658 5 658 6 658 7 658 8 658 9 658 : 224 ; 231 ? 454 @ 786
    A 649 B 649 C 653 D 682 E 550 F 546 G 723 H 706 I 290 J 561 K 625 L 526 M 855 N 719 O 780 P 595 Q 780
    R 630 S 549 T 543 U 666 V 633 W 884 X 595 Y 607 Z 548
    a 562 b 636 c 501 d 636 e 549 f 366 g 614 h 593 i 257 j 258 k 522 l 257 m 830 n 583 o 595 p 638 q 637
    r 412 s 458 t 372 u 558 v 519 w 762 x 481 y 534 z 480 ’ 213 “ 406 ” 406 € 730
"""
BOLD = """
    space 261 ! 261 " 430 # 749 $ 621 % 902 & 668 ' 215 ( 376 ) 376 * 396 + 506 , 242 - 349 . 245 / 402
    0 696 1 696 2 696 3 696 4 696 5 696 6 696 7 696 8 696 9 696 : 245 ; 262 ? 473 @ 807
    A 679 B 675 C 672 D 708 E 573 F 569 G 749 H 732 I 316 J 602 K 653 L 549 M 895 N 742 O 806 P 616 Q 806
    R 657 S 584 T 539 U 699 V 665 W 924 X 618 Y 647 Z 567
    a 583 b 658 c 506 d 658 e 560 f 397 g 624 h 623 i 282 j 282 k 552 l 285 m 868 n 613 o 613 p 662 q 660
    r 436 s 471 t 404 u 588 v 544 w 790 x 520 y 554 z 495 ’ 240 “ 473 ” 473 € 746
"""
WIDTHS = {"Regular": REGULAR, "Semibold": SEMIBOLD, "Bold": BOLD}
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
family = "Measured Friendly"
for number, text in {1: family, 2: style, 3: f"{family} {style}", 4: f"{family} {style}", 6: f"MeasuredFriendly-{style}"}.items():
    font["name"].setName(text, number, 3, 1, 0x409)
    font["name"].setName(text, number, 1, 0, 0)
for number in (16, 17, 18, 25):
    font["name"].removeNames(number)
font.flavor = "woff2"
font.save(output)
```

<!-- cspell:ignore ccmp figtree fonttools getattr glyf grotesk hanken hmtx instancer locl mkmk mulish nfkd nunito pyftsubset recalc unicodedata unicodes wght -- names of tools, fonts, font files and font tables -->
