"""Turns the objects of pdfminer.six into ours."""

from functools import lru_cache
from typing import TYPE_CHECKING, Any
from unicodedata import category

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage
from pdfminer.utils import apply_matrix_pt

from deterministic_parser.extraction.geometry import Direction
from deterministic_parser.extraction.letters import Letter
from deterministic_parser.extraction.records import Character
from deterministic_parser.extraction.visibility import DrawnCharacter, PageDrawing, Shape

if TYPE_CHECKING:
    from collections.abc import Hashable

    from pdfminer.utils import Point, Rect

    from deterministic_parser.extraction.geometry import Area, Frame
    from deterministic_parser.extraction.graphics import Clip
    from deterministic_parser.extraction.interpreter import Operand
    from deterministic_parser.extraction.picture import Colour

WHITESPACE = " \t\n\r\f\v"
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
COLOUR_SPACES = frozenset(("DeviceGray", "CalGray", "DeviceRGB", "CalRGB", "DeviceCMYK", "ICCBased"))


class DrawingReader:
    """Turns the objects of pdfminer.six into ours."""

    def __init__(self, frame: Frame) -> None:
        """Starts without any object."""
        self.drawing = PageDrawing(frame.area)
        self.images: list[Area] = []
        self._frame = frame
        self._limit: Rect | None = None
        self._clip: Area | None = None

    def read(self, container: LTContainer[Any]) -> None:
        """Adds what is in a page or in a form."""
        for part in container:
            if isinstance(part, LTContainer):
                self.read(part)
            else:
                self.add(part)

    def add(self, part: Operand) -> None:
        """Adds an object of the page."""
        area = self._frame.place(part.bbox)
        position = len(self.drawing.characters)
        if isinstance(part, LTChar):
            if not _is_blank(part.get_text()):
                self.drawing.characters.append(self._read_character(part, area))
        elif isinstance(part, LTImage):
            self.images.append(area)
            self.drawing.shapes.append(Shape(position, area, None, is_image=True))
        elif isinstance(part, LTCurve) and part.fill:
            self.drawing.shapes.append(_read_shape(part, position, area))

    def _read_character(self, part: Operand, area: Area) -> DrawnCharacter:
        direction = Direction.measure(part.matrix, part.direction)
        across, down = self._frame.place_point(part.matrix[4:])
        start, baseline = direction.turn(across, down)
        character = Character(
            part.get_text(),
            *area,
            size=part.font_size,
            angle=direction.angle,
            baseline=baseline,
            start=start,
            end=start + abs(part.adv) * direction.stretch,
        )
        origin = across, down
        if part.rise:
            # The letters of an exponent start above the line.
            point = apply_matrix_pt(part.matrix, (0, part.rise))
            origin = self._frame.place_point(point)
        place = direction.turn(*origin) if part.rise else (start, baseline)
        clip: Clip = part.graphicstate.clip
        return DrawnCharacter(
            character,
            part.render_mode,
            _read_colour(part),
            is_drawing=part.is_drawing,
            is_unseen=part.is_unseen,
            is_masked=part.graphicstate.is_masked or clip.is_rough,
            origin=origin,
            clip=self._place_limit(clip.limit),
            outline=part.outline,
            letter=_read_letter(part, character, place),
        )

    def _place_limit(self, limit: Rect | None) -> Area | None:
        # Most characters have the same one as the character before.
        if limit != self._limit:
            self._limit = limit
            self._clip = None if limit is None else self._frame.place(limit)
            # Most producers limit the drawing to the page, which hides nothing more than the page does.
            if self._clip is not None and self._clip.contains(self._frame.area):
                self._clip = None
        return self._clip


def _is_blank(text: str) -> bool:
    """Tells whether a text is whitespace; Python also calls some control characters whitespace."""
    if text.strip() or not text:
        return False
    others = set(text).difference(WHITESPACE)
    return "Cc" not in map(category, others)


def _read_letter(part: Operand, character: Character, place: Point) -> Letter:
    start, baseline = place
    return Letter(
        character.text,
        character.angle,
        start,
        baseline,
        character.size,
        width=character.end - character.start,
        font=part.fontname,
        line=part.line,
        string=part.string,
        is_drawing=part.is_drawing,
        stated_size=part.stated_size,
        has_width=part.has_width,
        has_any_width=part.has_any_width,
    )


def _read_shape(part: Operand, position: int, area: Area) -> Shape:
    return Shape(position, area, _convert_colour(part.non_stroking_color), is_rectangle=part.is_single_rectangle)


def _read_colour(part: Operand) -> Colour | None:
    state = part.graphicstate
    space, colour = state.ncs, state.ncolor
    if part.render_mode in STROKE_MODES:
        space, colour = state.scs, state.scolor
    return _convert_colour(colour) if space.name in COLOUR_SPACES else None


# Most documents have only a few colours.
@lru_cache
def _convert_colour(colour: Hashable) -> Colour | None:
    """Turns a colour into red, green and blue, unless it is the name of a pattern."""
    parts = colour if isinstance(colour, tuple) else (colour,)
    if not all(isinstance(part, int | float) for part in parts):
        return None
    if len(parts) == 1:
        parts *= 3
    elif len(parts) == 4:  # noqa: PLR2004 -- cyan, magenta, yellow and black
        *inks, black = parts
        paper = 1 - black
        parts = tuple((1 - ink) * paper for ink in inks)
    return tuple(_convert_share(part) for part in parts)


def _convert_share(share: float) -> int:
    limited = min(1, max(0, share))
    return round(limited * FULL_COLOUR)
