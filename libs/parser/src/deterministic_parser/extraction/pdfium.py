"""Asks PDFium, a second library, to check what pdfplumber says about a page. It is never a source of text."""

import re
from contextlib import closing
from ctypes import byref, c_double
from dataclasses import dataclass
from math import sqrt
from typing import TYPE_CHECKING
from unicodedata import normalize

import pypdfium2  # type: ignore[import-untyped]  # it has no type information
from pypdfium2 import raw as pdfium_functions

from deterministic_parser.extraction.overprint import Placed, find_distinct
from deterministic_parser.extraction.records import UNKNOWN_CID

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction.records import Character

Colour = tuple[int, ...]

CHANNELS = 3
PICTURE_SCALE = 2.0
MAX_PICTURE_PIXELS = 4_000_000
# Below it, a small letter may leave no trace in the picture.
MIN_PICTURE_SCALE = 1.0
SOFT_HYPHEN = 0xAD
# Ligatures and letters of a certain shape, which PDFium counts as the letters that they stand for.
PRESENTATION_FORMS = re.compile("[\ufb00-\ufdff\ufe70-\ufeff]")


@dataclass(frozen=True, slots=True)
class Picture:
    """A page as an image."""

    width: int
    height: int
    scale: float
    pixels: bytes

    def find_single_colour(self, character: Character) -> Colour | None:
        """Returns the colour at the place of a character, if it is the same everywhere."""
        rows = list(self._cut_rows(character))
        if not rows or not rows[0]:
            return None
        colour = rows[0][:CHANNELS]
        plain = colour * (len(rows[0]) // CHANNELS)
        # Nearly every letter crosses the middle, so for most of them one row is enough.
        middle = rows[len(rows) // 2]
        if middle == plain and set(rows) == {plain}:
            return tuple(colour)
        return None

    def _cut_rows(self, character: Character) -> Iterator[bytes]:
        left, right = self._to_pixels(character.left, character.right, self.width)
        top, bottom = self._to_pixels(character.top, character.bottom, self.height)
        stride = self.width * CHANNELS
        length = max(0, right - left) * CHANNELS
        for row in range(top, bottom):
            start = row * stride + left * CHANNELS
            yield self.pixels[start : start + length]

    def _to_pixels(self, start: float, end: float, limit: int) -> tuple[int, int]:
        first = max(0, round(start * self.scale))
        last = max(first + 1, round(end * self.scale))
        return first, min(limit, last)


class SecondOpinion:
    """A PDF as PDFium sees it. It stays open, because opening a large file for each page takes too long."""

    def __init__(self, pdf: bytes) -> None:
        """Opens the PDF."""
        self._document = pypdfium2.PdfDocument(pdf)

    @property
    def page_count(self) -> int:
        """The number of pages."""
        return len(self._document)

    def draw(self, page_index: int) -> Picture | None:
        """Returns a picture of a page, unless the page is so large that the picture would be too coarse."""
        with closing(self._document[page_index]) as page:
            width, height = page.get_size()
            scale = min(PICTURE_SCALE, sqrt(MAX_PICTURE_PIXELS / (width * height)))
            if scale < MIN_PICTURE_SCALE:
                return None
            bitmap = page.render(scale=scale, may_draw_forms=False, draw_annots=False)
            image = bitmap.to_pil().convert("RGB")
        return Picture(image.width, image.height, scale, image.tobytes())

    def count_missing(self, page_index: int, characters: Sequence[Character], unread_count: int) -> int:
        """Counts the characters of a page that PDFium has and that we did not find, visible or not."""
        ours = find_distinct([character.placed for character in characters])
        # PDFium leaves out some of the letters that are printed twice, which would make up for lost ones.
        has_overprint = len(ours) < len(characters)
        with closing(self._document[page_index]) as page:
            # Closing the page closes its text too.
            text = page.get_textpage()
            positions = range(pdfium_functions.FPDFText_CountChars(text))
            drawn = [position for position in positions if _is_drawn(text, position)]
            letters = [_place(text, position) for position in drawn] if has_overprint else []
        expected_count = len(find_distinct(letters)) if has_overprint else len(drawn)
        found_count = sum(_count_units(letter.text) for letter in ours)
        return max(0, expected_count - found_count - unread_count)


def _place(text: pypdfium2.PdfTextPage, position: int) -> Placed:
    across, down = c_double(), c_double()
    pdfium_functions.FPDFText_GetCharOrigin(text, position, byref(across), byref(down))
    code = pdfium_functions.FPDFText_GetUnicode(text, position)
    return Placed(chr(code), across.value, down.value)


def _count_units(text: str) -> int:
    """Counts a character in the way of PDFium, which counts units of UTF-16."""
    if len(text) == 1 and text.isascii():
        return 1
    if UNKNOWN_CID.fullmatch(text):
        return 1
    shown = normalize("NFKC", text) if PRESENTATION_FORMS.search(text) else text
    units = shown.encode("utf-16-le", "surrogatepass")
    return max(1, len(units) // 2)


def _is_drawn(text: pypdfium2.PdfTextPage, position: int) -> bool:
    code = pdfium_functions.FPDFText_GetUnicode(text, position)
    # pdfplumber returns a soft hyphen as a space.
    if code == SOFT_HYPHEN or chr(code).isspace():
        return False
    return not pdfium_functions.FPDFText_IsGenerated(text, position)
