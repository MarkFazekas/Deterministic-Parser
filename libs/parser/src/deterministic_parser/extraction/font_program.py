"""Reads the glyphs of a font that is embedded in a PDF."""

from fractions import Fraction
from io import BytesIO
from itertools import pairwise
from typing import TYPE_CHECKING, Any, Protocol

from fontTools.cffLib import CFFFontSet  # type: ignore[import-untyped]  # it has no type information
from fontTools.ttLib import TTFont  # type: ignore[import-untyped]
from pdfminer.pdftypes import PDFStream, dict_value, resolve1, stream_value

from deterministic_parser.extraction.glyph_names import read_name
from deterministic_parser.extraction.outlines import Point, digest, find_drawn_letters

if TYPE_CHECKING:
    from collections.abc import Mapping

# Whatever fontTools returns.
type Font = Any
# The format of the table in which a font states a name for each glyph. Another common one states none, and a third is
# a fixed list, which is wrong for a font of which only a part is embedded.
OWN_NAMES = 2
OPEN_TYPE_START = b"OTTO"
# Far more than any letter has.
MAX_POINTS = 2000
BYTES_PER_GLYPH = 2


class Program(Protocol):
    """The glyphs of a font, by their number."""

    def find_letter(self, number: int) -> str | None:
        """Returns what the name of a glyph stands for, or nothing if that is not certain."""

    def find_outline(self, number: int) -> str | None:
        """Returns a short value for the outline of a glyph, or nothing if there is none."""


class TrueTypeProgram:
    """A TrueType font."""

    def __init__(self, program: bytes) -> None:
        """Opens the font."""
        font: Font = TTFont(BytesIO(program), lazy=True)
        self.font = font
        self._units: int = font["head"].unitsPerEm

    def find_letter(self, number: int) -> str | None:
        """Returns what the name of a glyph stands for."""
        names = self.font.get("post")
        if names is None or names.formatType != OWN_NAMES:
            return None
        return read_name(self.font.getGlyphName(number))

    def find_outline(self, number: int) -> str | None:
        """Returns a short value for the outline of a glyph."""
        glyphs = self.font["glyf"]
        glyph = glyphs[self.font.getGlyphName(number)]
        coordinates, ends, flags = glyph.getCoordinates(glyphs)
        if len(flags) > MAX_POINTS:
            return None
        points = list(map(self._read_point, coordinates, flags, strict=True))
        # The table states the last point of each contour.
        starts = [0, *(end + 1 for end in ends)]
        contours = [points[slice(*edges)] for edges in pairwise(starts)]
        return digest(contours)

    def _read_point(self, place: tuple[float, float], flag: int) -> Point:
        across, up = (Fraction(length) / self._units for length in place)
        return Point(across, up, bool(flag & 1))


class CompactProgram:
    """A font in the compact format of Adobe (CFF), alone or in an OpenType font. Only its names are read."""

    def __init__(self, program: bytes) -> None:
        """Opens the font."""
        if program.startswith(OPEN_TYPE_START):
            fonts: Font = TTFont(BytesIO(program), lazy=True)["CFF "].cff
        else:
            fonts = CFFFontSet()
            fonts.decompile(BytesIO(program), None)
        first = fonts.topDictIndex[0]
        # A font with this entry has numbers instead of names.
        self._names: list[str] | None = None if hasattr(first, "ROS") else first.charset

    def find_letter(self, number: int) -> str | None:
        """Returns what the name of a glyph stands for."""
        return None if self._names is None else read_name(self._names[number])

    def find_outline(self, number: int) -> str | None:
        """Returns nothing, because no outlines of this kind are known."""


class EmbeddedGlyphs:
    """The glyphs of a composite font, whose codes are the numbers of the glyphs or lead to them."""

    def __init__(self, entries: Mapping[str, Any]) -> None:
        """Takes what the PDF states about the font."""
        self._program = _open_program(dict_value(entries["FontDescriptor"]))
        # Without a table the codes are the numbers.
        self._numbers: bytes | None = None
        table = resolve1(entries.get("CIDToGIDMap"))
        if isinstance(table, PDFStream):
            self._numbers = table.get_data()

    def identify(self, code: int) -> str | None:
        """Returns the letter, or nothing if it is not certain."""
        number = self._find_number(code)
        # The first glyph is the one for missing letters.
        if number == 0:
            return None
        named = self._program.find_letter(number)
        drawn = find_drawn_letters(self._program.find_outline(number))
        if named is None:
            return drawn if len(drawn) == 1 else None
        return named if named in drawn or not drawn else None

    def _find_number(self, code: int) -> int:
        if self._numbers is None:
            return code
        start = BYTES_PER_GLYPH * code
        return int.from_bytes(self._numbers[start : start + BYTES_PER_GLYPH])


def _open_program(descriptor: Mapping[str, object]) -> Program:
    true_type = descriptor.get("FontFile2")
    if true_type is None:
        return CompactProgram(stream_value(descriptor["FontFile3"]).get_data())
    return TrueTypeProgram(stream_value(true_type).get_data())
