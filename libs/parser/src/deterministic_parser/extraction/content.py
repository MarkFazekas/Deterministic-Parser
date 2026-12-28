"""Reads what the drawing commands of a page draw."""

from functools import cached_property
from typing import TYPE_CHECKING, Any
from unicodedata import category

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage

from deterministic_parser.extraction.geometry import Direction
from deterministic_parser.extraction.interpreter import UNDECODABLE
from deterministic_parser.extraction.records import UNKNOWN_CID, Character, CharacterTable
from deterministic_parser.extraction.visibility import DrawnCharacter, PageDrawing, Shape, find_invisible
from deterministic_parser.result import Image, Leftover

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.layout import LTComponent, LTPage

    from deterministic_parser.extraction.geometry import Area, Frame
    from deterministic_parser.extraction.interpreter import Operand, Unread
    from deterministic_parser.extraction.pdfium import Colour, SecondOpinion

# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))
WHITESPACE = " \t\n\r\f\v"
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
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
        characters = [drawn.character for drawn in self._drawing.characters]
        unread_count = self._unread.visible_codes + self._unread.invisible_codes
        self._missing_count = opinion.count_missing(self._page - 1, characters, unread_count)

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
        direction = Direction.measure(part.matrix, part.direction)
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
