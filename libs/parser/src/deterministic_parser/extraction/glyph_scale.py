"""Decides how large the letters of a font are. Every distance that depends on the size of a letter goes back to it.

A font may state a size that is far from what it draws: letters of 10 points at a stated size of 100 or of 1. The
widths of its letters tell, because they are about the same in all fonts, as a part of the size. All letters of a font
on a page count together, so that a dot or a dash does not make its font small.
"""

from collections import defaultdict
from statistics import median_high, median_low
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple
from unicodedata import category, east_asian_width, normalize

from pdfminer.fontmetrics import FONT_METRICS
from pdfminer.pdffont import PDFType3Font

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from pdfminer.pdffont import PDFFont

    from deterministic_parser.extraction.interpreter import Operand

# In the usual units of fonts.
USUAL_WIDTHS: Mapping[str, float] = FONT_METRICS["Helvetica"][1]
UNITS_PER_SIZE = 1000
# In units of the font size: the width of every letter in a font in which all have the same one.
FIXED_WIDTH = 0.6
SQUARE_WIDTH = 1
# The letters of scripts without capital letters, such as Hebrew and Thai, are often this narrow.
NARROW_WIDTH = 0.35
# By the category of the character. Symbols are missing, because they may have any width.
OTHER_WIDTHS: Mapping[str, float] = MappingProxyType(
    {
        "Lu": FIXED_WIDTH,
        "Ll": FIXED_WIDTH,
        "Nd": FIXED_WIDTH,
        "Lo": NARROW_WIDTH,
    }
)
# Very narrow and very wide fonts differ from the usual widths by less than this factor.
MAX_DIFFERENCE = 1.8
# The smallest and the largest size that a letter may have.
type Sizes = tuple[float, float]


class GlyphScale(NamedTuple):
    """How large the letters of a font are at the size 1; it is exactly 1 if the font states the right size."""

    height: float
    # How far the box of a letter reaches below the line; it is negative.
    descent: float

    @classmethod
    def measure(cls, font: PDFFont, codes: Mapping[str, int]) -> GlyphScale:
        """Takes the letters of a page, with their codes."""
        # The widths of vertical text are the heights of its letters.
        known = {} if font.is_vertical() else codes
        widths = {text: font.char_width(known[text]) for text in known}
        height = _choose_height(_list_sizes(widths) or _find_box_size(font))
        # The box of a font that draws its letters with commands may have any height.
        box_height = abs(font.get_height()) if isinstance(font, PDFType3Font) else 1
        return cls(height, font.get_descent() * height / (box_height or 1))


def measure_fonts(characters: Iterable[Operand]) -> dict[object, GlyphScale]:
    """Measures the fonts of all characters of a page."""
    codes: defaultdict[PDFFont, dict[str, int]] = defaultdict(dict)
    for character in characters:
        known = codes[character.drawn_string.font]
        known.setdefault(character.get_text(), character.code)
    return {font: GlyphScale.measure(font, codes[font]) for font in codes}


def _choose_height(sizes: Sequence[Sizes]) -> float:
    """Returns 1, which is the size that the font states, unless most of the sizes are far from it.

    So letters that look the same have the same size, whatever font draws them. Only the rest is an estimate.
    """
    if not sizes:
        return 1
    lowest: float = median_high([smallest for smallest, _ in sizes])
    highest: float = median_low([largest for _, largest in sizes])
    if highest * MAX_DIFFERENCE < 1:
        return highest
    return lowest if lowest > MAX_DIFFERENCE else 1


def _list_sizes(widths: Mapping[str, float]) -> list[Sizes]:
    """Returns the smallest and the largest size that the width of each letter allows.

    An "i" is narrow in most fonts, and as wide as all other letters in some.
    """
    sizes = []
    for text, width in widths.items():
        usual = _find_usual_width(text)
        if width and usual:
            smallest = abs(width) / max(usual, FIXED_WIDTH)
            largest = abs(width) / min(usual, FIXED_WIDTH)
            sizes.append((smallest, largest))
    return sizes


def _find_box_size(font: PDFFont) -> list[Sizes]:
    """Returns the size of the letters if nothing is known about their widths.

    Only a font that draws its letters with commands may have any scale. If its box is empty, its letters are about as
    high as the widest of them is wide.
    """
    if not isinstance(font, PDFType3Font):
        return []
    widest: float = max(font.widths.values(), default=0)
    size = abs(font.get_height() or widest * font.hscale)
    return [(size, size)] if size else []


def _find_usual_width(text: str) -> float:
    """Returns how wide a letter is in units of the font size; 0 if that differs too much between fonts."""
    if len(text) != 1 or text.isspace():
        return 0
    # An accent does not make a letter wider.
    letter = text if text in USUAL_WIDTHS else normalize("NFKD", text)[0]
    usual = USUAL_WIDTHS.get(letter)
    if usual is not None:
        return usual / UNITS_PER_SIZE
    if east_asian_width(letter) == "W":
        return SQUARE_WIDTH
    return OTHER_WIDTHS.get(category(letter), 0)
