"""Reads what the drawing commands of a page draw."""

import re
from math import atan2, cos, degrees, hypot, radians, sin
from typing import TYPE_CHECKING, Any
from unicodedata import category, normalize

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage

from deterministic_parser.extraction.interpreter import UNDECODABLE
from deterministic_parser.extraction.records import Character, CharacterTable
from deterministic_parser.extraction.visibility import DrawnCharacter, PageDrawing, Shape, find_invisible
from deterministic_parser.result import Image, Leftover

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.layout import LTComponent, LTPage

    from deterministic_parser.extraction.geometry import Area, Frame
    from deterministic_parser.extraction.interpreter import Unread
    from deterministic_parser.extraction.pdfium import Colour, SecondOpinion

# What pdfminer.six writes for a character that has no Unicode value.
UNKNOWN_CID = re.compile(r"\(cid:\d+\)")
# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))
WHITESPACE = " \t\n\r\f\v"
# Ligatures and letters of a certain shape, which PDFium counts as the letters that they stand for.
PRESENTATION_FORMS = re.compile("[\ufb00-\ufdff\ufe70-\ufeff]")
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
FULL_TURN = 360
COLOUR_SPACES = frozenset(("DeviceGray", "CalGray", "DeviceRGB", "CalRGB", "DeviceCMYK", "ICCBased"))


class PageContent:
    """The characters and images that a page draws, as far as they are visible."""

    def __init__(self, layout: LTPage, frame: Frame, opinion: SecondOpinion) -> None:
        """Reads the objects of the page."""
        self._page = layout.pageid
        self._frame = frame
        self._images: list[Area] = []
        self._drawing = PageDrawing(self._page - 1, frame.area)
        self._unread: Unread = layout.unread  # type: ignore[attr-defined]  # our interpreter adds it
        for part in _walk(layout):
            self._add(part)
        self._invisible = find_invisible(self._drawing, opinion)
        # Whatever pdfplumber lost without our noticing, PDFium has.
        self._missing_count = max(0, opinion.count_characters(self._page - 1) - self._count_drawn())

    @property
    def invisible_count(self) -> int:
        """How many characters cannot be seen."""
        return len(self._invisible) + self._unread.invisible_codes

    @property
    def images(self) -> tuple[Image, ...]:
        """The images."""
        return tuple(Image(page=self._page, box=area.box) for area in self._images)

    @property
    def readable(self) -> CharacterTable:
        """The visible characters that have a valid Unicode value."""
        return CharacterTable.collect([character for character in self._list_visible() if _is_valid(character.text)])

    @property
    def undecodable(self) -> tuple[Leftover, ...]:
        """The visible characters that have none; for those that were lost, only their number is known."""
        invalid = [character for character in self._list_visible() if not _is_valid(character.text)]
        leftovers = [
            Leftover(text=character.text or UNDECODABLE, page=self._page, box=character.box) for character in invalid
        ]
        lost_count = self._unread.visible_codes + self._missing_count
        if lost_count:
            leftovers.append(self._describe_somewhere(UNDECODABLE * lost_count))
        return tuple(leftovers)

    @property
    def pattern_texts(self) -> tuple[Leftover, ...]:
        """The texts of the tiling patterns."""
        return tuple(self._describe_somewhere(text) for text in self._unread.pattern_texts if text)

    def _describe_somewhere(self, text: str) -> Leftover:
        """Describes text of which only the page is known."""
        return Leftover(text=text, page=self._page, box=self._frame.area.box)

    def _list_visible(self) -> Iterator[Character]:
        for index, drawn in enumerate(self._drawing.characters):
            if index not in self._invisible:
                yield drawn.character

    def _count_drawn(self) -> int:
        """Counts all characters in the way of PDFium."""
        count = sum(_count_letters(drawn.character.text) for drawn in self._drawing.characters)
        return count + self._unread.visible_codes + self._unread.invisible_codes

    def _add(self, part: LTComponent) -> None:
        area = self._frame.place(part.bbox)
        position = len(self._drawing.characters)
        if isinstance(part, LTChar):
            if not _is_blank(part.get_text()):
                self._drawing.characters.append(self._read_character(part, area))
        elif isinstance(part, LTImage):
            self._images.append(area)
            self._drawing.shapes.append(Shape(position, area, None, is_image=True))
        elif isinstance(part, LTCurve) and part.fill:
            self._drawing.shapes.append(_read_shape(part, position, area))

    def _read_character(self, part: Any, area: Area) -> DrawnCharacter:  # noqa: ANN401 -- our interpreter adds to it
        across = part.matrix[0] * part.direction
        up = part.matrix[1] * part.direction
        angle = round(degrees(atan2(up, across))) % FULL_TURN
        start, baseline = self._turn(part.matrix, radians(angle))
        length = abs(part.adv) * hypot(across, up)
        character = Character(
            part.get_text(),
            *area,
            size=part.font_size,
            angle=angle,
            baseline=baseline,
            start=start,
            end=start + length,
        )
        return DrawnCharacter(character, part.render_mode, _read_colour(part), is_drawing=part.is_drawing)

    def _turn(self, matrix: tuple[float, ...], angle: float) -> tuple[float, float]:
        """Returns the start and the baseline of a character in the page that is turned by the angle of its text."""
        from_left = matrix[4] - self._frame.left
        from_top = self._frame.top - matrix[5]
        cosine, sine = cos(angle), sin(angle)
        return from_left * cosine - from_top * sine, from_top * cosine + from_left * sine


def _walk(container: LTContainer[Any]) -> Iterator[LTComponent]:
    for part in container:
        if isinstance(part, LTContainer):
            yield from _walk(part)
        else:
            yield part


def _count_letters(text: str) -> int:
    if UNKNOWN_CID.fullmatch(text):
        return 1
    shown = normalize("NFKC", text) if PRESENTATION_FORMS.search(text) else text
    return max(1, len(shown))


def _is_blank(text: str) -> bool:
    """Tells whether a text is whitespace; Python also calls some control characters whitespace."""
    if text.strip() or not text:
        return False
    return not any(category(sign) == "Cc" for sign in text if sign not in WHITESPACE)


def _is_valid(text: str) -> bool:
    if len(text) == 1 and text.isascii():
        return text.isprintable()
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return INVALID_CATEGORIES.isdisjoint(map(category, text))


def _read_shape(part: Any, position: int, area: Area) -> Shape:  # noqa: ANN401 -- our interpreter adds to it
    return Shape(position, area, _convert_colour(part.non_stroking_color), is_rectangle=part.is_single_rectangle)


def _read_colour(part: Any) -> Colour | None:  # noqa: ANN401 -- our interpreter adds to it
    state = part.graphicstate
    space, colour = state.ncs, state.ncolor
    if part.render_mode in STROKE_MODES:
        space, colour = state.scs, state.scolor
    return _convert_colour(colour) if space.name in COLOUR_SPACES else None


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
    return tuple(_convert_share(part) for part in parts)


def _convert_share(share: float) -> int:
    limited = min(1, max(0, share))
    return round(limited * FULL_COLOUR)
