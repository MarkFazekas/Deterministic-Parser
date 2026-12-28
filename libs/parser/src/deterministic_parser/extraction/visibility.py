"""Finds text that is in the PDF but cannot be seen.

Only what is certain counts, because text that is called invisible is not data. So two things must agree: what the
drawing commands say, and that the place of the character has one single colour in a picture of the page.
"""

from contextlib import suppress
from dataclasses import dataclass, field
from math import sqrt
from typing import TYPE_CHECKING

import pypdfium2

from deterministic_parser.extraction.interpreter import INVISIBLE_MODE

if TYPE_CHECKING:
    from PIL.Image import Image as Picture

    from deterministic_parser.extraction.records import CharacterTable
    from deterministic_parser.result import Box

Colour = tuple[int, ...]

WHITE: Colour = (255, 255, 255)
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
    box: Box
    # Empty for an image and for a colour that cannot be told.
    colour: Colour | None


@dataclass(frozen=True, slots=True)
class PageDrawing:
    """How the characters of a page were drawn."""

    characters: CharacterTable
    render_modes: list[int] = field(default_factory=list)
    colours: list[Colour | None] = field(default_factory=list)
    shapes: list[Shape] = field(default_factory=list)


class PagePictures:
    """Draws the pages of a PDF, each only when somebody asks for it."""

    def __init__(self, pdf: bytes) -> None:
        """Keeps the PDF."""
        self._pdf = pdf

    def draw(self, page_index: int) -> tuple[Picture, float] | None:
        """Returns a picture of the page and its scale, or nothing if PDFium cannot draw it."""
        with suppress(pypdfium2.PdfiumError), pypdfium2.PdfDocument(self._pdf) as document:
            page = document[page_index]
            width, height = page.get_size()
            scale = min(PICTURE_SCALE, sqrt(MAX_PICTURE_PIXELS / (width * height)))
            bitmap = page.render(scale=scale, may_draw_forms=False, draw_annots=False)
            return bitmap.to_pil().convert("RGB"), scale
        return None


def find_invisible(drawing: PageDrawing, page: Box, page_index: int, pictures: PagePictures) -> set[int]:
    """Returns the characters that are certainly invisible."""
    characters = drawing.characters
    invisible = {
        index
        for index, mode in enumerate(drawing.render_modes)
        if mode == INVISIBLE_MODE or _is_outside(characters, index, page)
    }
    doubtful = [index for index in _find_doubtful(drawing) if index not in invisible]
    answer = pictures.draw(page_index) if doubtful else None
    if answer is not None:
        picture, scale = answer
        invisible.update(index for index in doubtful if _is_hidden(drawing, index, picture, scale))
    return invisible


def _is_outside(characters: CharacterTable, index: int, page: Box) -> bool:
    is_beside = characters.right[index] < page.left or characters.left[index] > page.right
    return is_beside or characters.bottom[index] < page.top or characters.top[index] > page.bottom


def _find_doubtful(drawing: PageDrawing) -> list[int]:
    """Finds the characters that need a look at the picture; most pages have none, and a picture takes time."""
    characters = drawing.characters
    lowest = min((bottom - top for top, bottom in zip(characters.top, characters.bottom, strict=True)), default=0)
    # The lines of a table are too thin to hide a character.
    shapes = [shape for shape in drawing.shapes if shape.box.bottom - shape.box.top >= lowest]
    last_cover = max((shape.position for shape in shapes), default=0)
    backgrounds = {shape.colour for shape in shapes} | {WHITE}
    has_image = None in backgrounds
    return [
        index
        for index, colour in enumerate(drawing.colours)
        if index < last_cover
        or drawing.render_modes[index] == CLIP_MODE
        or (colour is not None and (has_image or colour in backgrounds))
    ]


def _is_hidden(drawing: PageDrawing, index: int, picture: Picture, scale: float) -> bool:
    characters = drawing.characters
    seen = _find_single_colour(picture, characters, index, scale)
    if seen is None:
        return False
    colour = drawing.colours[index]
    has_colour_of_background = colour is not None and all(
        abs(one - other) <= COLOUR_TOLERANCE for one, other in zip(colour, seen, strict=True)
    )
    return (
        has_colour_of_background
        or drawing.render_modes[index] == CLIP_MODE
        or any(shape.position > index and _contains(shape.box, characters, index) for shape in drawing.shapes)
    )


def _find_single_colour(picture: Picture, characters: CharacterTable, index: int, scale: float) -> Colour | None:
    left = max(0, round(characters.left[index] * scale))
    top = max(0, round(characters.top[index] * scale))
    right = min(picture.width, max(left + 1, round(characters.right[index] * scale)))
    bottom = min(picture.height, max(top + 1, round(characters.bottom[index] * scale)))
    if left >= right or top >= bottom:
        return None
    ranges = [channel.getextrema() for channel in picture.crop((left, top, right, bottom)).split()]
    if any(darkest != lightest for darkest, lightest in ranges):
        return None
    return tuple(int(darkest) for darkest, _ in ranges)


def _contains(box: Box, characters: CharacterTable, index: int) -> bool:
    is_beside = characters.left[index] < box.left or characters.right[index] > box.right
    return not is_beside and characters.top[index] >= box.top and characters.bottom[index] <= box.bottom
