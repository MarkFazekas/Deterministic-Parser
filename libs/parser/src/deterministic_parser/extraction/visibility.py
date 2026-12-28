"""Finds text that is in the PDF but cannot be seen.

Only what is certain counts, because text that is called invisible is not data. So two things must agree: what the
drawing commands say, and that the place of the character has one single colour in a picture of the page. The commands
alone are enough where they leave no doubt: in a layer that is off, for full transparency and outside the page.
"""

from dataclasses import dataclass, field
from operator import sub
from typing import TYPE_CHECKING

from deterministic_parser.extraction.graphics import CLIP_MODE, INVISIBLE_MODE

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.utils import Point

    from deterministic_parser.extraction.geometry import Area
    from deterministic_parser.extraction.letters import Letter
    from deterministic_parser.extraction.pdfium import PageOpinion
    from deterministic_parser.extraction.picture import Colour, Picture
    from deterministic_parser.extraction.records import Character
    from deterministic_parser.extraction.unnamed import FontLetters

WHITE: Colour = (255, 255, 255)
# Two programs may round a colour in different ways.
COLOUR_TOLERANCE = 2
# In points. A smaller letter may leave no trace in the picture, although it can be seen when the page is enlarged.
MIN_READABLE_SIZE = 3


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

    def covers(self, place: Area, seen: Colour) -> bool:
        """Tells whether it hides a character that was drawn before it, at whose place one colour is seen."""
        is_filled = self.is_image or (self.is_rectangle and _is_same(self.colour, seen))
        return is_filled and self.area.contains(place)


@dataclass(frozen=True, slots=True)
class DrawnCharacter:
    """A character and how it was drawn."""

    character: Character
    render_mode: int
    # Empty for a colour that cannot be told.
    colour: Colour | None
    # A Type 3 font draws its characters with commands, and the place that it states for them is often wrong.
    is_drawing: bool
    # Hidden with its layer or fully transparent, whatever is at its place.
    is_unseen: bool
    # Something may hide it in part, so only the picture can tell.
    is_masked: bool
    # Where it starts, and the area outside which it is not drawn, if there is one.
    origin: Point
    clip: Area | None
    # How far its outline reaches out of its ink.
    outline: float
    letter: Letter
    # Tells which letter it is if the PDF does not.
    font_letters: FontLetters

    @property
    def is_placed(self) -> bool:
        """Tells whether its place is known, which it is not if the font does not state the width."""
        return not self.is_drawing and not self.character.area.is_empty

    @property
    def is_never_drawn(self) -> bool:
        """Tells whether the commands leave no doubt that nobody can see it, wherever it is."""
        is_in_invisible_mode = self.render_mode == INVISIBLE_MODE and not self.is_drawing
        is_clipped_away = self.clip is not None and self.clip.is_empty
        return self.is_unseen or is_in_invisible_mode or is_clipped_away

    @property
    def is_cut(self) -> bool:
        """Tells whether a part of its box is outside the area to which the drawing is limited."""
        if self.clip is None or not self.is_placed:
            return False
        return not self.clip.contains(self.character)


@dataclass(frozen=True, slots=True)
class PageDrawing:
    """What a page draws, in the order in which it draws it."""

    area: Area
    characters: list[DrawnCharacter] = field(default_factory=list)
    shapes: list[Shape] = field(default_factory=list)


def find_invisible(drawing: PageDrawing, opinion: PageOpinion) -> set[int]:
    """Returns the positions of the characters that are certainly invisible."""
    invisible = set(_find_never_seen(drawing, opinion))
    invisible.update(_find_clipped(drawing, invisible, opinion))
    doubtful = set(_find_doubtful(drawing)).difference(invisible)
    picture = opinion.draw() if doubtful else None
    if picture is not None:
        judge = _PictureJudge(drawing, picture, opinion)
        hidden = (index for index in doubtful if judge.is_hidden(index))
        invisible.update(hidden)
    return invisible


def _find_never_seen(drawing: PageDrawing, opinion: PageOpinion) -> Iterator[int]:
    """Finds the characters that no picture could show."""
    for index, drawn in enumerate(drawing.characters):
        is_outside = drawn.is_placed and drawing.area.is_apart(drawn.character)
        if is_outside:
            # Its ink may reach out of its box and into the page.
            ink = opinion.find_ink(drawn)
            is_outside = ink is None or drawing.area.is_apart(ink)
        if drawn.is_never_drawn or is_outside:
            yield index


def _find_clipped(drawing: PageDrawing, invisible: set[int], opinion: PageOpinion) -> Iterator[int]:
    """Finds the characters that lie outside the area to which the drawing was limited.

    Other text is often at the same place, such as the next cell of a table, so a picture proves nothing here. A
    letter may also be larger than the box that its font states, so PDFium says where its ink is.
    """
    for index, drawn in enumerate(drawing.characters):
        # Most characters have no limit.
        if drawn.clip is None or index in invisible or not drawn.is_cut:
            continue
        ink = opinion.find_ink(drawn)
        if ink is not None and drawn.clip.is_apart(ink):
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
        is_mode_doubtful = drawn.render_mode == CLIP_MODE or drawn.is_masked
        if index < last_cover or is_colour_doubtful or is_mode_doubtful:
            yield index


class _PictureJudge:
    """Decides with a picture of the page whether characters can be seen."""

    def __init__(self, drawing: PageDrawing, picture: Picture, opinion: PageOpinion) -> None:
        self._drawing = drawing
        self._picture = picture
        self._opinion = opinion

    def is_hidden(self, index: int) -> bool:
        """Tells whether the character certainly leaves no trace, and whether the commands explain it."""
        drawn = self._drawing.characters[index]
        place = drawn.character.area
        if not drawn.is_placed or self._picture.find_single_colour(place) is None:
            return False
        # Fonts state boxes that are too low or too small, so the ink counts as well.
        ink = self._opinion.find_ink(drawn)
        if ink is not None:
            place = place.join(ink)
        seen = self._picture.find_single_colour(place)
        if seen is None:
            return False
        if drawn.render_mode == CLIP_MODE or _is_same(drawn.colour, seen):
            return True
        if drawn.is_masked and ink is not None and drawn.character.size >= MIN_READABLE_SIZE:
            return True
        later = (shape for shape in self._drawing.shapes if shape.position > index)
        return any(shape.covers(place, seen) for shape in later)


def _is_same(colour: Colour | None, seen: Colour) -> bool:
    if colour is None:
        return False
    distances = map(abs, map(sub, colour, seen, strict=True))
    return all(distance <= COLOUR_TOLERANCE for distance in distances)
