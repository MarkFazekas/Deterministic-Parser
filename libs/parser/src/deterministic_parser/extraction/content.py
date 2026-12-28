"""Reads what the drawing commands of a page draw."""

import re
from math import atan2, cos, degrees, hypot, radians, sin
from typing import TYPE_CHECKING, Any
from unicodedata import category

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage

from deterministic_parser.extraction.interpreter import UNDECODABLE
from deterministic_parser.extraction.records import CharacterTable
from deterministic_parser.extraction.visibility import Colour, PageDrawing, PagePictures, Shape, find_invisible
from deterministic_parser.result import Box, Image, Leftover

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.layout import LTComponent, LTPage

    from deterministic_parser.extraction.geometry import Frame

# What pdfminer.six writes for a character that has no Unicode value.
UNKNOWN_CID = re.compile(r"\(cid:\d+\)")
# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))
WHITESPACE = " \t\n\r\f\v"
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
COLOUR_SPACES = frozenset(("DeviceGray", "CalGray", "DeviceRGB", "CalRGB", "DeviceCMYK", "ICCBased"))


def is_blank(text: str) -> bool:
    """Tells whether a text is whitespace, which has no ink."""
    return not text.strip() and not any(category(sign) == "Cc" and sign not in WHITESPACE for sign in text)


class PageContent:
    """The characters and images that a page draws, as far as they are visible."""

    def __init__(self, layout: LTPage, frame: Frame, pictures: PagePictures) -> None:
        """Reads the objects of the page."""
        self._drawing = PageDrawing(CharacterTable())
        self._frame = frame
        self._images: list[Box] = []
        for item in _walk(layout):
            self._add(item)
        self._invisible = find_invisible(self._drawing, frame.box, layout.pageid - 1, pictures)
        self.invisible_count = len(self._invisible)

    def list_images(self, page_number: int) -> tuple[Image, ...]:
        """Lists the images."""
        return tuple(Image(page=page_number, box=box) for box in self._images)

    def split_characters(self, page_number: int) -> tuple[CharacterTable, tuple[Leftover, ...]]:
        """Separates the visible characters that have a valid Unicode value from those that have none."""
        characters = self._drawing.characters
        visible = [index for index in range(len(characters)) if index not in self._invisible]
        readable = [index for index in visible if _is_valid(characters.texts[index])]
        undecodable = tuple(
            Leftover(text=characters.texts[index] or UNDECODABLE, page=page_number, box=characters.box(index))
            for index in sorted(set(visible).difference(readable))
        )
        return characters.select(readable), undecodable

    def _add(self, item: LTComponent) -> None:
        box = self._frame.place(item.bbox)
        if isinstance(item, LTChar):
            if not is_blank(item.get_text()):
                self._add_character(item, box)
        elif isinstance(item, LTImage):
            self._images.append(box)
            self._drawing.shapes.append(Shape(len(self._drawing.characters), box, None))
        elif isinstance(item, LTCurve) and item.fill:
            colour = _convert_colour(item.non_stroking_color)
            self._drawing.shapes.append(Shape(len(self._drawing.characters), box, colour))

    def _add_character(self, item: Any, box: Box) -> None:  # noqa: ANN401 -- our interpreter adds attributes to it
        characters = self._drawing.characters
        characters.texts.append(item.get_text())
        characters.left.append(box.left)
        characters.top.append(box.top)
        characters.right.append(box.right)
        characters.bottom.append(box.bottom)
        characters.size.append(item.font_size)
        self._add_position(item)
        state = item.graphicstate
        self._drawing.render_modes.append(item.render_mode)
        raw_colour = state.scolor if item.render_mode in STROKE_MODES else state.ncolor
        space = state.scs if item.render_mode in STROKE_MODES else state.ncs
        self._drawing.colours.append(_convert_colour(raw_colour) if space.name in COLOUR_SPACES else None)

    def _add_position(self, item: Any) -> None:  # noqa: ANN401 -- our interpreter adds attributes to it
        across, up, _, _, x, y = item.matrix
        angle = round(degrees(atan2(up * item.direction, across * item.direction))) % 360
        cosine, sine = cos(radians(angle)), sin(radians(angle))
        left, height = x - self._frame.left, self._frame.top - y
        start = left * cosine - height * sine
        characters = self._drawing.characters
        characters.angle.append(angle)
        characters.baseline.append(height * cosine + left * sine)
        characters.start.append(start)
        characters.end.append(start + abs(item.adv) * hypot(across, up))


def _walk(container: LTContainer[Any]) -> Iterator[LTComponent]:
    for item in container:
        if isinstance(item, LTContainer):
            yield from _walk(item)
        else:
            yield item


def _is_valid(text: str) -> bool:
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return text.isascii() and text.isprintable() or not any(category(sign) in INVALID_CATEGORIES for sign in text)


def _convert_colour(colour: object) -> Colour | None:
    """Turns a colour into red, green and blue; other colour spaces give nothing."""
    parts = colour if isinstance(colour, tuple) else (colour,)
    if not all(isinstance(part, int | float) for part in parts):
        return None
    if len(parts) == 1:
        parts *= 3
    elif len(parts) == 4:  # noqa: PLR2004 -- cyan, magenta, yellow and black
        *inks, black = parts
        parts = tuple((1 - ink) * (1 - black) for ink in inks)
    return tuple(round(min(1, max(0, part)) * FULL_COLOUR) for part in parts)
