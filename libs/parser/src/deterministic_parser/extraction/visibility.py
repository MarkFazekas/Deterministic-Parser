"""Finds text that is in the PDF but cannot be seen.

Only what is certain counts, because text that is called invisible is not data. So two things must agree: what the
drawing commands say, and that the place of the character has one single colour in a picture of the page.
"""

from dataclasses import dataclass, field
from operator import sub
from typing import TYPE_CHECKING

from deterministic_parser.extraction.interpreter import CLIP_MODE, INVISIBLE_MODE

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.geometry import Area
    from deterministic_parser.extraction.pdfium import Colour, Picture, SecondOpinion
    from deterministic_parser.extraction.records import Character

WHITE: Colour = (255, 255, 255)
# Two programs may round a colour in different ways.
COLOUR_TOLERANCE = 2


@dataclass(frozen=True, slots=True)
class Shape:
    """A filled area or an image, which can be the background of a character."""

    # How many characters were drawn before it.
    position: int
    area: Area
    # Empty for an image and for a colour that cannot be told.
    colour: Colour | None
    # Only an image or a single rectangle fills its whole area, so only they can cover a character.
    is_image: bool = False
    is_rectangle: bool = False

    def covers(self, character: Character, seen: Colour) -> bool:
        """Tells whether it hides a character that was drawn before it, at whose place one colour is seen."""
        is_filled = self.is_image or (self.is_rectangle and _is_same(self.colour, seen))
        return is_filled and self.area.contains(character)


@dataclass(frozen=True, slots=True)
class DrawnCharacter:
    """A character and how it was drawn."""

    character: Character
    render_mode: int
    # Empty for a colour that cannot be told.
    colour: Colour | None
    # A Type 3 font draws its characters with commands, and the place that it states for them is often wrong.
    is_drawing: bool


@dataclass(frozen=True, slots=True)
class PageDrawing:
    """What a page draws, in the order in which it draws it."""

    page_index: int
    area: Area
    characters: list[DrawnCharacter] = field(default_factory=list)
    shapes: list[Shape] = field(default_factory=list)


def find_invisible(drawing: PageDrawing, opinion: SecondOpinion) -> set[int]:
    """Returns the positions of the characters that are certainly invisible."""
    invisible = set(_find_never_seen(drawing))
    doubtful = set(_find_doubtful(drawing)).difference(invisible)
    picture = opinion.draw(drawing.page_index) if doubtful else None
    if picture is not None:
        hidden = (index for index in doubtful if _is_hidden(drawing, index, picture))
        invisible.update(hidden)
    return invisible


def _find_never_seen(drawing: PageDrawing) -> Iterator[int]:
    """Finds the characters that no picture could show."""
    for index, drawn in enumerate(drawing.characters):
        is_never_seen = drawn.render_mode == INVISIBLE_MODE or drawing.area.is_apart(drawn.character)
        if is_never_seen and not drawn.is_drawing:
            yield index


def _find_doubtful(drawing: PageDrawing) -> Iterator[int]:
    """Finds the characters that need a look at the picture; most pages have none, and a picture takes time."""
    heights = [drawn.character.bottom - drawn.character.top for drawn in drawing.characters]
    lowest = min(heights, default=0)
    # The lines of a table are too thin to hide a character.
    shapes = [shape for shape in drawing.shapes if shape.area.height >= lowest]
    last_cover = max((shape.position for shape in shapes), default=0)
    backgrounds = {shape.colour for shape in shapes}
    backgrounds.add(WHITE)
    has_image = any(shape.is_image for shape in shapes)
    for index, drawn in enumerate(drawing.characters):
        is_colour_doubtful = has_image or drawn.colour in backgrounds
        if index < last_cover or is_colour_doubtful or drawn.render_mode == CLIP_MODE:
            yield index


def _is_hidden(drawing: PageDrawing, index: int, picture: Picture) -> bool:
    drawn = drawing.characters[index]
    if drawn.is_drawing:
        return False
    seen = picture.find_single_colour(drawn.character)
    if seen is None:
        return False
    if drawn.render_mode == CLIP_MODE or _is_same(drawn.colour, seen):
        return True
    later = (shape for shape in drawing.shapes if shape.position > index)
    return any(shape.covers(drawn.character, seen) for shape in later)


def _is_same(colour: Colour | None, seen: Colour) -> bool:
    if colour is None:
        return False
    distances = map(abs, map(sub, colour, seen, strict=True))
    return all(distance <= COLOUR_TOLERANCE for distance in distances)
