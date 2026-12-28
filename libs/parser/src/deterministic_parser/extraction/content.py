"""Reads what the drawing commands of a page draw."""

import re
from functools import cached_property
from math import atan2, cos, degrees, hypot, radians, sin
from typing import TYPE_CHECKING, Any, NamedTuple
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
    from deterministic_parser.extraction.interpreter import Operand, Unread
    from deterministic_parser.extraction.pdfium import Colour, SecondOpinion

# What pdfminer.six writes for a character that has no Unicode value.
UNKNOWN_CID = re.compile(r"\(cid:\d+\)")
# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))
WHITESPACE = " \t\n\r\f\v"
# Ligatures and letters of a certain shape, which the second library counts as the letters that they stand for.
PRESENTATION_FORMS = re.compile("[\ufb00-\ufdff\ufe70-\ufeff]")
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
FULL_TURN = 360
COLOUR_SPACES = frozenset(("DeviceGray", "CalGray", "DeviceRGB", "CalRGB", "DeviceCMYK", "ICCBased"))


class PageContent:
    """The characters and images that a page draws, as far as they are visible."""

    def __init__(self, layout: LTPage, frame: Frame, opinion: SecondOpinion) -> None:
        """Reads the objects of the page."""
        self._page: int = layout.pageid
        self._area = frame.area
        reader = _DrawingReader(PageDrawing(self._page - 1, frame.area), frame)
        for part in _walk(layout):
            reader.add(part)
        self._images = reader.images
        self._drawing = reader.drawing
        self._unread: Unread = layout.unread  # type: ignore[attr-defined]  # our interpreter adds it
        self._invisible = find_invisible(self._drawing, opinion)
        # It finds whatever pdfplumber lost without our noticing.
        expected_count = opinion.count_characters(self._page - 1)
        self._missing_count = max(0, expected_count - self._count_drawn())

    @property
    def invisible_count(self) -> int:
        """How many characters cannot be seen."""
        return len(self._invisible) + self._unread.invisible_codes

    @property
    def images(self) -> tuple[Image, ...]:
        """The images."""
        boxes = [area.box for area in self._images]
        return tuple(Image(page=self._page, box=box) for box in boxes)

    @property
    def readable(self) -> CharacterTable:
        """The visible characters that have a valid Unicode value."""
        valid = [character for character in self._visible if _is_valid(character.text)]
        return CharacterTable.collect(valid)

    @property
    def undecodable(self) -> tuple[Leftover, ...]:
        """The visible characters that have none; for those that were lost, only their number is known."""
        invalid = (character for character in self._visible if not _is_valid(character.text))
        leftovers = [self._describe(character.text, character.area) for character in invalid]
        lost_count = self._unread.visible_codes + self._missing_count
        if lost_count:
            leftovers.append(self._describe(UNDECODABLE * lost_count, self._area))
        return tuple(leftovers)

    @property
    def pattern_texts(self) -> tuple[Leftover, ...]:
        """The texts of the tiling patterns, of which only the page is known."""
        texts = filter(None, self._unread.pattern_texts)
        return tuple(self._describe(text, self._area) for text in texts)

    @cached_property
    def _visible(self) -> list[Character]:
        drawn = enumerate(self._drawing.characters)
        return [one.character for index, one in drawn if index not in self._invisible]

    def _describe(self, text: str, area: Area) -> Leftover:
        return Leftover(text=text or UNDECODABLE, page=self._page, box=area.box)

    def _count_drawn(self) -> int:
        """Counts all characters in the way of PDFium."""
        texts = [drawn.character.text for drawn in self._drawing.characters]
        unread_count = self._unread.visible_codes + self._unread.invisible_codes
        return sum(map(_count_letters, texts)) + unread_count


class _DrawingReader:
    """Turns the objects of pdfminer.six into ours."""

    def __init__(self, drawing: PageDrawing, frame: Frame) -> None:
        self.drawing = drawing
        self.images: list[Area] = []
        self._frame = frame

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
        direction = _Direction.measure(part)
        start, baseline = direction.turn(
            across=part.matrix[4] - self._frame.left,
            down=self._frame.top - part.matrix[5],
        )
        character = Character(
            part.get_text(),
            *area,
            size=part.font_size,
            angle=direction.angle,
            baseline=baseline,
            start=start,
            end=start + abs(part.adv) * direction.stretch,
        )
        return DrawnCharacter(
            character,
            part.render_mode,
            _read_colour(part),
            is_drawing=part.is_drawing,
        )


class _Direction(NamedTuple):
    """The direction in which a text runs."""

    # In whole degrees.
    angle: int
    stretch: float

    @classmethod
    def measure(cls, part: Operand) -> _Direction:
        """Reads it from the matrix of a character."""
        across = part.matrix[0] * part.direction
        up = part.matrix[1] * part.direction
        angle = round(degrees(atan2(up, across)))
        return cls(angle % FULL_TURN, hypot(across, up))

    def turn(self, across: float, down: float) -> tuple[float, float]:
        """Returns the start and the baseline of a character in the page that is turned until its text is horizontal."""
        angle = radians(self.angle)
        start = across * cos(angle) - down * sin(angle)
        baseline = down * cos(angle) + across * sin(angle)
        return start, baseline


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
    others = set(text).difference(WHITESPACE)
    return "Cc" not in map(category, others)


def _is_valid(text: str) -> bool:
    if len(text) == 1 and text.isascii():
        return text.isprintable()
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return not INVALID_CATEGORIES.intersection(map(category, text))


def _read_shape(part: Operand, position: int, area: Area) -> Shape:
    return Shape(position, area, _convert_colour(part.non_stroking_color), is_rectangle=part.is_single_rectangle)


def _read_colour(part: Operand) -> Colour | None:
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
        paper = 1 - black
        parts = tuple((1 - ink) * paper for ink in inks)
    return tuple(_convert_share(part) for part in parts)


def _convert_share(share: float) -> int:
    limited = min(1, max(0, share))
    return round(limited * FULL_COLOUR)
