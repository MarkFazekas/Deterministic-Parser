"""Asks PDFium, a second library, to check what pdfplumber says about a page. It is never a source of text."""

from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from ctypes import byref, c_double
from functools import cached_property
from itertools import islice
from math import sqrt
from typing import TYPE_CHECKING

import pypdfium2  # type: ignore[import-untyped]  # it has no type information
from pypdfium2 import raw as pdfium_functions

from deterministic_parser.extraction.picture import Picture
from deterministic_parser.extraction.units import count_units, split_units

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction.geometry import Area, Frame
    from deterministic_parser.extraction.visibility import DrawnCharacter

PICTURE_SCALE = 2.0
MAX_PICTURE_PIXELS = 4_000_000
# Below it, a small letter may leave no trace in the picture.
MIN_PICTURE_SCALE = 1.0
SOFT_HYPHEN = 0xAD
HYPHENS = frozenset((ord("-"), SOFT_HYPHEN))
# What PDFium has instead of one that splits a word at the end of a line.
HYPHEN_AT_THE_END = 2
# Where a character is, and its position in the text of PDFium.
type Unit = tuple[float, float, int]
# Some of our letters, and the positions of the same letters in the text of PDFium.
type SetAside = tuple[set[int], set[int]]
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
        bitmap = self._page.render(scale=scale, may_draw_forms=False, draw_annots=False)
        image = bitmap.to_pil().convert("RGB")
        return Picture(image.width, image.height, scale, image.tobytes())

    def find_ink(self, drawn: DrawnCharacter) -> Area | None:
        """Returns the place of the ink of a character, if PDFium has the same character there."""
        position = next(self._find_units(drawn), None)
        if position is None:
            return None
        edges = [c_double() for _ in range(4)]
        pdfium_functions.FPDFText_GetCharBox(self._text, position, *map(byref, edges))
        left, right, bottom, top = [edge.value for edge in edges]
        ink = self._frame.place_raw([left, bottom, right, top])
        return None if ink.is_empty else ink.widen(drawn.outline)

    def count_missing(self, drawn: Sequence[DrawnCharacter], near: set[int], unread_count: int) -> int:
        """Counts the characters that PDFium has and that we did not find, visible or not.

        PDFium leaves out some of the letters that are printed twice, which would make up for lost ones. So all
        letters that have another one near them are set aside on both sides, by their places.
        """
        left_out, aside = self._set_aside(drawn, near)
        compared = set(range(len(drawn))) - left_out
        found = count_units([drawn[index].character.text for index in compared])
        expected = Counter[int]()
        for code, positions in self._positions.items():
            expected[code] = len(set(positions) - aside)
        # pdfplumber returns some of the soft hyphens as spaces, which we leave out.
        expected[SOFT_HYPHEN] = min(expected[SOFT_HYPHEN], found[SOFT_HYPHEN])
        return max(0, expected.total() - found.total() - unread_count)

    def _set_aside(self, drawn: Sequence[DrawnCharacter], near: set[int]) -> SetAside:
        """Returns the letters that are not compared, and the positions of their twins in the text of PDFium."""
        left_out = set(near)
        positions: set[int] = set()
        known: dict[object, list[int]] = {}
        for index in sorted(near):
            one = drawn[index]
            place = one.character.text, one.origin, one.letter.em
            if place not in known:
                known[place] = list(self._find_units(one))
            twins = known[place]
            if not one.letter.has_any_width:
                # PDFium guesses the widths and may have the letter at another place. All letters of ours seem to be at
                # the first place, so only one of them can be the one that PDFium has there.
                twins = [position for position in twins if position not in positions][:1]
            positions.update(twins)
            if not twins and not one.letter.has_width:
                left_out.remove(index)
        return left_out, positions

    @cached_property
    def _text(self) -> pypdfium2.PdfTextPage:
        # Closing the page closes its text too.
        for index in range(pdfium_functions.FPDFPage_CountObjects(self._page)):
            _forget_replacements(pdfium_functions.FPDFPage_GetObject(self._page, index), 0)
        return self._page.get_textpage()

    @cached_property
    def _positions(self) -> dict[int, list[int]]:
        """The positions of the characters that are drawn, by their code."""
        text = self._text
        positions: defaultdict[int, list[int]] = defaultdict(list)
        for position in range(pdfium_functions.FPDFText_CountChars(text)):
            code = pdfium_functions.FPDFText_GetUnicode(text, position)
            is_generated = pdfium_functions.FPDFText_IsGenerated(text, position)
            if not is_generated and not chr(code).isspace():
                positions[code].append(position)
        return positions

    def _find_units(self, drawn: DrawnCharacter) -> Iterator[int]:
        """Finds everything that PDFium has at the place of a character and that is a part of it."""
        codes = set(split_units(drawn.character.text))
        if not codes.isdisjoint(HYPHENS):
            codes.add(HYPHEN_AT_THE_END)
        for code in codes:
            yield from self._find_code(code, drawn)

    def _find_code(self, code: int, drawn: DrawnCharacter) -> Iterator[int]:
        """Finds the characters with a code that start at the same place."""
        places = self._list_places(code)
        reach = SAME_ORIGIN * drawn.letter.em
        across, down = drawn.origin
        first = bisect_left(places, (across - reach,))
        for other_across, other_down, position in islice(places, first, None):
            if other_across > across + reach:
                break
            if abs(other_down - down) <= reach:
                yield position

    def _list_places(self, code: int) -> list[Unit]:
        """Returns the place and the position of each character with a code, from left to right."""
        if code not in self._places:
            places = []
            for position in self._positions.get(code, ()):
                across, up = c_double(), c_double()
                pdfium_functions.FPDFText_GetCharOrigin(self._text, position, byref(across), byref(up))
                place = self._frame.place_raw_point((across.value, up.value))
                places.append((*place, position))
            self._places[code] = sorted(places)
        return self._places[code]


def _forget_replacements(drawn: object, depth: int) -> None:
    """Makes PDFium return the text that is drawn and not the one that the PDF states instead of it."""
    is_form = pdfium_functions.FPDFPageObj_GetType(drawn) == pdfium_functions.FPDF_PAGEOBJ_FORM
    if is_form and depth < MAX_FORM_DEPTH:
        for index in range(pdfium_functions.FPDFFormObj_CountObjects(drawn)):
            _forget_replacements(pdfium_functions.FPDFFormObj_GetObject(drawn, index), depth + 1)
    for index in range(pdfium_functions.FPDFPageObj_CountMarks(drawn)):
        mark = pdfium_functions.FPDFPageObj_GetMark(drawn, index)
        pdfium_functions.FPDFPageObjMark_RemoveParam(drawn, mark, b"ActualText")
