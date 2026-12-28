"""Reads what the drawing commands of a page draw."""

import re
from math import atan2, cos, degrees, hypot, radians, sin
from typing import TYPE_CHECKING, Any
from unicodedata import category

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage

from deterministic_parser.extraction.interpreter import UNDECODABLE
from deterministic_parser.extraction.records import Character, CharacterTable
from deterministic_parser.extraction.visibility import (
    Colour,
    DrawnCharacter,
    PageDrawing,
    PictureMaker,
    Shape,
    find_invisible,
)
from deterministic_parser.result import Image, Leftover

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.layout import LTComponent, LTPage

    from deterministic_parser.extraction.geometry import Area, Frame

# What pdfminer.six writes for a character that has no Unicode value.
UNKNOWN_CID = re.compile(r"\(cid:\d+\)")
# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))
WHITESPACE = " \t\n\r\f\v"
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
FULL_TURN = 360
COLOUR_SPACES = frozenset(("DeviceGray", "CalGray", "DeviceRGB", "CalRGB", "DeviceCMYK", "ICCBased"))


class PageContent:
    """The characters and images that a page draws, as far as they are visible."""

    def __init__(self, layout: LTPage, frame: Frame, pictures: PictureMaker) -> None:
        """Reads the objects of the page."""
        self._page = layout.pageid
        self._frame = frame
        self._images: list[Area] = []
        self._drawing = PageDrawing(self._page - 1, frame.area)
        for part in _walk(layout):
            self._add(part)
        invisible = find_invisible(self._drawing, pictures)
        self.invisible_count = len(invisible)
        drawn = enumerate(self._drawing.characters)
        self._visible = [one.character for index, one in drawn if index not in invisible]

    @property
    def images(self) -> tuple[Image, ...]:
        """The images."""
        return tuple(Image(page=self._page, box=area.box) for area in self._images)

    @property
    def readable(self) -> CharacterTable:
        """The visible characters that have a valid Unicode value."""
        return CharacterTable.collect([character for character in self._visible if _is_valid(character.text)])

    @property
    def undecodable(self) -> tuple[Leftover, ...]:
        """The visible characters that have none."""
        characters = (character for character in self._visible if not _is_valid(character.text))
        return tuple(
            Leftover(text=character.text or UNDECODABLE, page=self._page, box=character.box) for character in characters
        )

    def _add(self, part: LTComponent) -> None:
        area = self._frame.place(part.bbox)
        if isinstance(part, LTChar):
            if not _is_blank(part.get_text()):
                self._drawing.characters.append(self._read_character(part, area))
        elif isinstance(part, LTImage):
            self._images.append(area)
            self._add_shape(area, None)
        elif isinstance(part, LTCurve) and part.fill:
            self._add_shape(area, _convert_colour(part.non_stroking_color))

    def _add_shape(self, area: Area, colour: Colour | None) -> None:
        self._drawing.shapes.append(Shape(len(self._drawing.characters), area, colour))

    def _read_character(self, part: Any, area: Area) -> DrawnCharacter:  # noqa: ANN401 -- our interpreter adds to it
        across, up = (step * part.direction for step in part.matrix[:2])
        angle = round(degrees(atan2(up, across))) % FULL_TURN
        cosine, sine = cos(radians(angle)), sin(radians(angle))
        from_left = part.matrix[4] - self._frame.left
        from_top = self._frame.top - part.matrix[5]
        start = from_left * cosine - from_top * sine
        character = Character(
            part.get_text(),
            *area,
            size=part.font_size,
            angle=angle,
            baseline=from_top * cosine + from_left * sine,
            start=start,
            end=start + abs(part.adv) * hypot(across, up),
        )
        return DrawnCharacter(character, part.render_mode, _read_colour(part))


def _walk(container: LTContainer[Any]) -> Iterator[LTComponent]:
    for part in container:
        if isinstance(part, LTContainer):
            yield from _walk(part)
        else:
            yield part


def _is_blank(text: str) -> bool:
    """Tells whether a text is whitespace; Python also calls some control characters whitespace."""
    if text.strip() or not text:
        return False
    return not any(category(sign) == "Cc" and sign not in WHITESPACE for sign in text)


def _is_valid(text: str) -> bool:
    if text.isascii() and text.isprintable() and len(text) == 1:
        return True
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return not any(category(sign) in INVALID_CATEGORIES for sign in text)


def _read_colour(part: Any) -> Colour | None:  # noqa: ANN401 -- our interpreter adds to it
    state = part.graphicstate
    is_outline = part.render_mode in STROKE_MODES
    space = state.scs if is_outline else state.ncs
    if space.name not in COLOUR_SPACES:
        return None
    return _convert_colour(state.scolor if is_outline else state.ncolor)


def _convert_colour(colour: object) -> Colour | None:
    """Turns a colour into red, green and blue, unless it is the name of a pattern."""
    parts = colour if isinstance(colour, tuple) else (colour,)
    if not all(isinstance(part, int | float) for part in parts):
        return None
    if len(parts) == 1:
        parts *= 3
    elif len(parts) == 4:  # noqa: PLR2004 -- cyan, magenta, yellow and black
        *inks, black = parts
        parts = tuple((1 - ink) * (1 - black) for ink in inks)
    return tuple(round(min(1, max(0, part)) * FULL_COLOUR) for part in parts)
