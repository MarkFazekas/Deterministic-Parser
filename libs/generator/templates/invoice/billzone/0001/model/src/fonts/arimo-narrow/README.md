# Arimo Narrow

Stands in for Arial Narrow. It is the [Arimo](../../../../../../../../shared/src/fonts/arimo/README.md) of `@generator/shared` with all letters 82% as wide, because every letter of Arial Narrow that the originals embed, regular and bold, has 82% of the width of the same letter in Arial. Its upright strokes are a little thinner than those of Arial Narrow. The licence is the SIL Open Font License in [OFL.txt](OFL.txt), which allows changed files and here reserves no font name.

The files hold the same characters as Arimo, without kerning. To make them again with [fonttools](https://github.com/fonttools/fonttools) and brotli, for `regular` and `bold`, run this with the Arimo file and the new file as arguments:

```python
import sys
from fontTools import subset
from fontTools.ttLib import TTFont

options = subset.Options(layout_features=["ccmp", "locl"], name_IDs=["*"], notdef_outline=True)
font = TTFont(sys.argv[1], recalcTimestamp=False)
subsetter = subset.Subsetter(options)
subsetter.populate(unicodes=font.getBestCmap())
subsetter.subset(font)

glyphs = font["glyf"]
for name in font.getGlyphOrder():
    glyph = glyphs[name]
    if glyph.isComposite():
        for part in glyph.components:
            part.x = round(part.x * 0.82)
    elif glyph.numberOfContours > 0:
        glyph.coordinates.scale((0.82, 1))
        glyph.coordinates.toInt()
for name in font.getGlyphOrder():
    glyphs[name].recalcBounds(glyphs)
    font["hmtx"][name] = (round(font["hmtx"][name][0] * 0.82), getattr(glyphs[name], "xMin", 0))
for record in font["name"].names:
    if record.nameID in (1, 3, 4, 6):
        record.string = str(record).replace("Arimo", "ArimoNarrow" if record.nameID == 6 else "Arimo Narrow")
font.flavor = "woff2"
font.save(sys.argv[2])
```

<!-- cspell:ignore ccmp elif fonttools getattr glyf hmtx locl notdef recalc subsetter unicodes woff -- names of tools, font tables and font features -->
