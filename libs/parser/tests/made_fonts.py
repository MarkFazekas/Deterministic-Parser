"""Makes small fonts from outlines, and PDFs in which such a font does not say which letters it draws."""

from io import BytesIO
from typing import TYPE_CHECKING

from fontTools.fontBuilder import FontBuilder  # type: ignore[import-untyped]  # it has no type information
from fontTools.pens.t2CharStringPen import T2CharStringPen  # type: ignore[import-untyped]
from fontTools.pens.ttGlyphPen import TTGlyphPen  # type: ignore[import-untyped]
from fontTools.ttLib import TTFont  # type: ignore[import-untyped]
from made_pdfs import PAGE_HEIGHT, make_pdf, make_stream

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

type Point = tuple[float, float]
# The corners of each contour.
type Outline = tuple[Sequence[Point], ...]

# The units per em of the outlines below.
INTER_UNITS = 2816


def draw_corners(across: Sequence[float], up: Sequence[float]) -> Outline:
    """Draws one contour with straight lines."""
    return (tuple(zip(across, up, strict=True)),)


def draw_bar(left: float, bottom: float, right: float, top: float) -> Outline:
    """Draws a rectangle."""
    return draw_corners((right, right, left, left), (top, bottom, bottom, top))


# Letters of Inter 3.19 Regular, a free font. The raised ones stand beside capital letters and digits.
RAISED_HYPHEN = draw_bar(200, 914, 1096, 1134)
RAISED_EN_DASH = draw_bar(0, 914, 1408, 1134)
MINUS = draw_bar(288, 688, 1568, 912)
_BRACKET_EDGES = (-256, -60)
_LOW, _INNER = _BRACKET_EDGES
RAISED_BRACKET = draw_corners(
    across=(332, 332, 924, 924, 556, 556, 924, 924),
    up=(_LOW, 2304, 2304, 2108, 2108, _INNER, _INNER, _LOW),
)
# The capital "I" looks the same in Latin, Greek and Cyrillic, and the small "l" is also a Roman numeral.
CAPITAL_I = draw_bar(248, 0, 496, 2048)
SMALL_L = draw_bar(216, 0, 452, 2048)
# No letter of a known font.
STEP = draw_corners(
    across=(100, 100, 500, 500, 900, 900),
    up=(0, 900, 900, 500, 500, 0),
)

HELVETICA = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
# Every letter has the value U+0000.
_CODES = range(1, 10)
NO_LETTERS = b" ".join(b"<%04X> <0000>" % number for number in _CODES)
CMAP = (
    b"/CIDInit /ProcSet findresource begin begincmap /CMapName /Own def "
    b"1 begincodespacerange <0000> <FFFF> endcodespacerange 9 beginbfchar %b endbfchar endcmap end" % NO_LETTERS
)
FONTS = (
    b"/Font << /F1 %b /F2 << /Type /Font /Subtype /Type0 /BaseFont /Sample /Encoding /Identity-H "
    b"/DescendantFonts [1000 0 R] /ToUnicode 1001 0 R >> /F3 << /Type /Font /Subtype /Type0 /BaseFont /Sample "
    b"/Encoding /Identity-H /DescendantFonts [1005 0 R] /ToUnicode 1001 0 R >> >>" % HELVETICA
)
DESCENDANT = (
    b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Sample /DW 500 /CIDToGIDMap %b "
    b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor %d 0 R >>"
)
DESCRIPTOR = (
    b"<< /Type /FontDescriptor /FontName /Sample /Flags 4 /FontBBox [0 -200 1000 800] /Ascent 800 /Descent -200 "
    b"/ItalicAngle 0 /CapHeight 700 /StemV 80 /FontFile2 %d 0 R >>"
)


def make_font(
    outlines: Mapping[str, Outline],
    units: int = INTER_UNITS,
    *,
    has_names: bool = False,
    characters: Mapping[int, str] | None = None,
) -> bytes:
    """Makes a TrueType font with these letters, which get the numbers from 1 on; `characters` is its code table."""
    names = [".notdef", *outlines]
    glyphs = {name: _draw(outlines.get(name, ())) for name in names}
    builder = FontBuilder(units, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap(characters or {})
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(dict.fromkeys(names, (units // 2, 0)))
    builder.setupHorizontalHeader()
    builder.setupPost(keepGlyphNames=has_names)
    program = BytesIO()
    builder.save(program)
    return program.getvalue()


def make_compact_font(name: str, *, is_open_type: bool) -> bytes:
    """Makes a font in the compact format (CFF) with one letter, alone or in an OpenType font."""
    names = [".notdef", name]
    pen = T2CharStringPen(500, None)
    empty = pen.getCharString()
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({})
    builder.setupCFF("Sample", {}, dict.fromkeys(names, empty), {})
    builder.setupHorizontalMetrics(dict.fromkeys(names, (500, 0)))
    builder.setupHorizontalHeader()
    builder.setupPost(keepGlyphNames=False)
    program = BytesIO()
    builder.save(program)
    if is_open_type:
        return program.getvalue()
    return bytes(TTFont(BytesIO(program.getvalue())).getTableData("CFF "))


def make_compact_pdf(font: bytes, *drawings: bytes) -> bytes:
    """Makes the same PDF with a font in the compact format."""
    pdf = make_unnamed_pdf(font, *drawings)
    return pdf.replace(b"/CIDFontType2", b"/CIDFontType0").replace(b"/FontFile2", b"/FontFile3")


def make_unnamed_pdf(
    font: bytes,
    *drawings: bytes,
    glyph_map: bytes | None = None,
    namesake: bytes = b"",
) -> bytes:
    """Makes a PDF whose font F2 maps every letter to U+0000.

    `glyph_map` has two bytes for the glyph of each code. `namesake` is another font with the same name, F3.
    """
    glyph_map_entry = b"1004 0 R" if glyph_map else b"/Identity"
    extra = {
        1000: DESCENDANT % (glyph_map_entry, 1002),
        1001: make_stream(CMAP),
        1002: DESCRIPTOR % 1003,
        1003: make_stream(font, b"/Length1 %d" % len(font)),
        1004: make_stream(glyph_map or b""),
        1005: DESCENDANT % (b"/Identity", 1006),
        1006: DESCRIPTOR % 1007,
        1007: make_stream(namesake, b"/Length1 %d" % len(namesake)),
    }
    return make_pdf(*drawings, resources=FONTS, extra=extra)


def draw_glyphs(left: float, baseline: float, *numbers: int, size: float = 10) -> bytes:
    """Draws letters of the font F2 by their numbers; the baseline counts from the top of the page."""
    codes = b"".join(b"%04X" % number for number in numbers)
    return b"BT /F2 %g Tf %g %g Td <%b> Tj ET " % (size, left, PAGE_HEIGHT - baseline, codes)


def _draw(outline: Outline) -> object:
    pen = TTGlyphPen(None)
    for first, *others in outline:
        pen.moveTo(first)
        for corner in others:
            pen.lineTo(corner)
        pen.closePath()
    return pen.glyph()
