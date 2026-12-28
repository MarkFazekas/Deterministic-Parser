"""Asks PDFium, a second library, to check what pdfplumber says about a page. It is never a source of text."""

from bisect import bisect_left
from collections import defaultdict
from contextlib import closing, contextmanager
from ctypes import byref, c_double
from functools import cached_property
from itertools import islice
from math import sqrt
from typing import TYPE_CHECKING

import pypdfium2  # type: ignore[import-untyped]  # it has no type information
from pypdfium2 import raw as pdfium_functions

from deterministic_parser.extraction.geometry import Area, Frame
from deterministic_parser.extraction.picture import Picture, draw
from deterministic_parser.extraction.units import Unit, find_equal_codes, split_units

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.visibility import DrawnCharacter

PICTURE_SCALE = 2.0
MAX_PICTURE_PIXELS = 4_000_000
# Below it, a small letter may leave no trace in the picture.
MIN_PICTURE_SCALE = 1.0
# In units of the font size. Both libraries read the same numbers, so only their rounding differs.
SAME_ORIGIN = 0.05
# More levels than any drawing has.
MAX_FORM_DEPTH = 32


class SecondOpinion:
    """A PDF as PDFium sees it. It stays open, because opening a large file for each page takes too long."""

    def __init__(self, pdf: bytes) -> None:
        """Opens the PDF."""
        self._document = pypdfium2.PdfDocument(pdf)

    @property
    def page_count(self) -> int:
        """The number of pages."""
        return len(self._document)

    @contextmanager
    def open_page(self, page_index: int, frame: Frame) -> Iterator[PageOpinion]:
        """Opens a page."""
        with closing(self._document[page_index]) as page:
            yield PageOpinion(page, frame)


class PageOpinion:
    """A page as PDFium sees it."""

    def __init__(self, page: pypdfium2.PdfPage, frame: Frame) -> None:
        """Is called by `SecondOpinion` only."""
        self._page = page
        self._frame = frame
        self._places: dict[int, list[Unit]] = {}

    def draw(self) -> Picture | None:
        """Returns a picture of the page, unless the page is so large that the picture would be too coarse."""
        width, height = self._page.get_size()
        scale = min(PICTURE_SCALE, sqrt(MAX_PICTURE_PIXELS / (width * height)))
        if scale < MIN_PICTURE_SCALE:
            return None
        return draw(self._page, Area(0, 0, width, height), scale)

    def draw_part(self, part: Area, scale: float) -> Picture | None:
        """Returns a picture of a part of the page, unless the part is too large or reaches out of the page."""
        page = Area(0, 0, *self._page.get_size())
        pixels = part.width * part.height * scale**2
        if pixels > MAX_PICTURE_PIXELS or not page.contains(part):
            return None
        return draw(self._page, part, scale)

    def find_ink(self, drawn: DrawnCharacter) -> Area | None:
        """Returns the place of the ink of a character, if PDFium has the same character there."""
        position = next(self.find_units(drawn), None)
        if position is None:
            return None
        edges = [c_double() for _ in range(4)]
        pdfium_functions.FPDFText_GetCharBox(self._text, position, *map(byref, edges))
        left, right, bottom, top = [edge.value for edge in edges]
        ink = self._frame.place_raw([left, bottom, right, top])
        return None if ink.is_empty else ink.widen(drawn.outline)

    @cached_property
    def positions(self) -> dict[int, list[int]]:
        """The positions of the characters that are drawn, by their code."""
        text = self._text
        positions: defaultdict[int, list[int]] = defaultdict(list)
        for position in range(pdfium_functions.FPDFText_CountChars(text)):
            code = pdfium_functions.FPDFText_GetUnicode(text, position)
            is_generated = pdfium_functions.FPDFText_IsGenerated(text, position)
            if not is_generated and not chr(code).isspace():
                positions[code].append(position)
        return positions

    def find_units(self, drawn: DrawnCharacter) -> Iterator[int]:
        """Finds everything that PDFium has at the place of a character and that is a part of it."""
        codes = split_units(drawn.character.text)
        for code in set().union(*map(find_equal_codes, codes)):
            yield from self._find_code(code, drawn)

    def list_places(self, code: int) -> list[Unit]:
        """Returns the place and the position of each character with a code, from left to right."""
        if code not in self._places:
            places = []
            for position in self.positions.get(code, ()):
                across, up = c_double(), c_double()
                pdfium_functions.FPDFText_GetCharOrigin(self._text, position, byref(across), byref(up))
                place = self._frame.place_raw_point((across.value, up.value))
                places.append((*place, position))
            self._places[code] = sorted(places)
        return self._places[code]

    @cached_property
    def _text(self) -> pypdfium2.PdfTextPage:
        # Closing the page closes its text too.
        for index in range(pdfium_functions.FPDFPage_CountObjects(self._page)):
            _forget_replacements(pdfium_functions.FPDFPage_GetObject(self._page, index), 0)
        return self._page.get_textpage()

    def _find_code(self, code: int, drawn: DrawnCharacter) -> Iterator[int]:
        """Finds the characters with a code that start at the same place."""
        places = self.list_places(code)
        reach = SAME_ORIGIN * drawn.letter.size
        across, down = drawn.origin
        first = bisect_left(places, (across - reach,))
        for other_across, other_down, position in islice(places, first, None):
            if other_across > across + reach:
                break
            if abs(other_down - down) <= reach:
                yield position


def _forget_replacements(drawn: object, depth: int) -> None:
    """Makes PDFium return the text that is drawn and not the one that the PDF states instead of it."""
    is_form = pdfium_functions.FPDFPageObj_GetType(drawn) == pdfium_functions.FPDF_PAGEOBJ_FORM
    if is_form and depth < MAX_FORM_DEPTH:
        for index in range(pdfium_functions.FPDFFormObj_CountObjects(drawn)):
            _forget_replacements(pdfium_functions.FPDFFormObj_GetObject(drawn, index), depth + 1)
    for index in range(pdfium_functions.FPDFPageObj_CountMarks(drawn)):
        mark = pdfium_functions.FPDFPageObj_GetMark(drawn, index)
        pdfium_functions.FPDFPageObjMark_RemoveParam(drawn, mark, b"ActualText")
