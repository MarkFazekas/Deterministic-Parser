"""Finds text that is in the PDF but cannot be seen.

Only what is certain counts, because text that is called invisible is not data. So two things must agree: what the
drawing commands say, and that the place of the character has one single colour in a picture of the page.
"""

from contextlib import closing, suppress
from dataclasses import dataclass, field
from functools import cached_property
from math import sqrt
from typing import TYPE_CHECKING

import pypdfium2  # type: ignore[import-untyped]  # it has no type information

from deterministic_parser.extraction.interpreter import INVISIBLE_MODE

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.geometry import Area
    from deterministic_parser.extraction.records import Character

Colour = tuple[int, ...]

WHITE: Colour = (255, 255, 255)
CHANNELS = 3
# Two programs may round a colour in different ways.
COLOUR_TOLERANCE = 2
CLIP_MODE = 7
PICTURE_SCALE = 2.0
MAX_PICTURE_PIXELS = 4_000_000


@dataclass(frozen=True, slots=True)
class Shape:
    """A filled area or an image, which can hide a character or be its background."""

    # How many characters were drawn before it.
    position: int
    area: Area
    # Empty for an image and for a colour that cannot be told.
    colour: Colour | None


@dataclass(frozen=True, slots=True)
class DrawnCharacter:
    """A character and how it was drawn."""

    character: Character
    render_mode: int
    # Empty for a colour that cannot be told.
    colour: Colour | None


@dataclass(frozen=True, slots=True)
class PageDrawing:
    """What a page draws, in the order in which it draws it."""

    page_index: int
    area: Area
    characters: list[DrawnCharacter] = field(default_factory=list)
    shapes: list[Shape] = field(default_factory=list)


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
        middle = len(rows) // 2
        is_plain = rows[middle] == plain and all(row == plain for row in rows)
        return tuple(colour) if is_plain else None

    def _cut_rows(self, character: Character) -> Iterator[bytes]:
        left, right = _to_pixels(character.left, character.right, self.scale, self.width)
        top, bottom = _to_pixels(character.top, character.bottom, self.scale, self.height)
        stride = self.width * CHANNELS
        for start in range(top * stride, bottom * stride, stride):
            yield self.pixels[start + left * CHANNELS : start + right * CHANNELS]


class PictureMaker:
    """Draws the pages of a PDF, each only when somebody asks for it."""

    def __init__(self, pdf: bytes) -> None:
        """Keeps the PDF."""
        self._pdf = pdf

    def draw(self, page_index: int) -> Picture | None:
        """Returns a picture of a page, or nothing if PDFium cannot draw it."""
        with suppress(pypdfium2.PdfiumError), closing(self._document[page_index]) as page:
            width, height = page.get_size()
            scale = min(PICTURE_SCALE, sqrt(MAX_PICTURE_PIXELS / (width * height)))
            image = page.render(scale=scale, may_draw_forms=False, draw_annots=False).to_pil().convert("RGB")
            return Picture(image.width, image.height, scale, image.tobytes())
        return None

    @cached_property
    def _document(self) -> pypdfium2.PdfDocument:
        # It stays open, because opening a large file for each page takes too long. The process reads only one file.
        return pypdfium2.PdfDocument(self._pdf)


def find_invisible(drawing: PageDrawing, pictures: PictureMaker) -> set[int]:
    """Returns the positions of the characters that are certainly invisible."""
    invisible = {
        index
        for index, drawn in enumerate(drawing.characters)
        if drawn.render_mode == INVISIBLE_MODE or _is_outside(drawn.character, drawing.area)
    }
    doubtful = [index for index in _find_doubtful(drawing) if index not in invisible]
    picture = pictures.draw(drawing.page_index) if doubtful else None
    if picture is not None:
        invisible.update(index for index in doubtful if _is_hidden(drawing, index, picture))
    return invisible


def _is_outside(character: Character, area: Area) -> bool:
    is_beside = character.right < area.left or character.left > area.right
    return is_beside or character.bottom < area.top or character.top > area.bottom


def _find_doubtful(drawing: PageDrawing) -> Iterator[int]:
    """Finds the characters that need a look at the picture; most pages have none, and a picture takes time."""
    lowest = min((drawn.character.bottom - drawn.character.top for drawn in drawing.characters), default=0)
    # The lines of a table are too thin to hide a character.
    shapes = [shape for shape in drawing.shapes if shape.area.bottom - shape.area.top >= lowest]
    last_cover = max((shape.position for shape in shapes), default=0)
    backgrounds = {shape.colour for shape in shapes} | {WHITE}
    has_image = None in backgrounds
    for index, drawn in enumerate(drawing.characters):
        may_be_covered = index < last_cover or drawn.render_mode == CLIP_MODE
        if may_be_covered or drawn.colour in backgrounds or (has_image and drawn.colour):
            yield index


def _is_hidden(drawing: PageDrawing, index: int, picture: Picture) -> bool:
    drawn = drawing.characters[index]
    background = picture.find_single_colour(drawn.character)
    if background is None:
        return False
    if drawn.render_mode == CLIP_MODE or _is_same(drawn.colour, background):
        return True
    return any(shape.position > index and _contains(shape.area, drawn.character) for shape in drawing.shapes)


def _is_same(colour: Colour | None, background: Colour) -> bool:
    if colour is None:
        return False
    return all(abs(one - other) <= COLOUR_TOLERANCE for one, other in zip(colour, background, strict=True))


def _contains(area: Area, character: Character) -> bool:
    is_beside = character.left < area.left or character.right > area.right
    return not is_beside and character.top >= area.top and character.bottom <= area.bottom


def _to_pixels(start: float, end: float, scale: float, limit: int) -> tuple[int, int]:
    first = max(0, round(start * scale))
    return first, min(limit, max(first + 1, round(end * scale)))
