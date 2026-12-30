"""Turns the objects of pdfminer.six into ours."""

from functools import lru_cache
from typing import TYPE_CHECKING, Any
from unicodedata import category

from pdfminer.layout import LTChar, LTContainer, LTCurve, LTImage
from pdfminer.utils import apply_matrix_pt, apply_matrix_rect

from deterministic_parser.extraction.geometry import Area, Direction, Frame
from deterministic_parser.extraction.glyph_scale import GlyphScale, measure_fonts
from deterministic_parser.extraction.letters import Letter
from deterministic_parser.extraction.records import Character
from deterministic_parser.extraction.visibility import DrawnCharacter, PageDrawing, Shape

if TYPE_CHECKING:
    from collections.abc import Hashable, Iterator

    from pdfminer.utils import Point, Rect

    from deterministic_parser.extraction.graphics import Clip
    from deterministic_parser.extraction.interpreter import Operand
    from deterministic_parser.extraction.picture import Colour

WHITESPACE = " \t\n\r\f\v"
# In units of the font size of the letter before a space: how far away the space starts, and its own font size.
SPACE_REACH = 0.15
LARGEST_SPACE = 1.5
STROKE_MODES = frozenset((1, 5))
FULL_COLOUR = 255
# How many letters mark a font of which the file has only a part.
PART_MARK = 6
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
        self._scales: dict[object, GlyphScale] = {}
        # The last character, if it was one.
        self._space: Character | None = None

    def read(self, page: LTContainer[Any]) -> None:
        """Adds what is in a page."""
        parts = list(_list_parts(page))
        characters = [part for part in parts if isinstance(part, LTChar)]
        self._scales = measure_fonts(characters)
        for part in parts:
            self.add(part)

    def add(self, part: Operand) -> None:
        """Adds an object of the page."""
        position = len(self.drawing.characters)
        if isinstance(part, LTChar):
            drawn = self._read_character(part)
            is_space = _is_blank(part.get_text())
            self._space = drawn.character if is_space else None
            if not is_space:
                self.drawing.characters.append(drawn)
            return
        area = self._frame.place(part.bbox)
        if isinstance(part, LTImage):
            self.images.append(area)
            self.drawing.shapes.append(Shape(position, area, None, is_image=True))
        elif isinstance(part, LTCurve) and part.fill:
            self.drawing.shapes.append(_read_shape(part, position, area))

    def _read_character(self, part: Operand) -> DrawnCharacter:
        string = part.drawn_string
        scale = self._scales[string.font]
        direction = Direction.measure(part.matrix, string.direction)
        origin = self._frame.place_point(part.matrix[4:])
        start, baseline = direction.turn(*origin)
        character = Character(
            part.get_text(),
            _read_font_name(part.fontname),
            *self._frame.place(_find_box(part, scale)),
            size=string.stated_size * scale.height,
            em=string.stated_em * direction.stretch * scale.height,
            angle=direction.angle,
            baseline=baseline,
            start=start,
            end=start + abs(part.adv) * direction.stretch,
            follows_space=self._follows_space(),
        )
        if string.rise:
            # The letters of an exponent start above the line.
            point = apply_matrix_pt(part.matrix, (0, string.rise))
            origin = self._frame.place_point(point)
        clip: Clip = part.graphicstate.clip
        return DrawnCharacter(
            character,
            string.render_mode,
            _read_colour(part),
            is_drawing=string.is_drawing,
            is_unseen=string.is_unseen,
            is_masked=part.graphicstate.is_masked or clip.is_rough,
            origin=origin,
            clip=self._place_limit(clip.limit),
            outline=string.outline,
            letter=_read_letter(part, character, direction.turn(*origin)),
        )

    def _follows_space(self) -> bool:
        """Tells whether the last character is a space that stands right behind the letter before it."""
        if self._space is None or not self.drawing.characters:
            return False
        return _is_behind(self._space, self.drawing.characters[-1].character)

    def _place_limit(self, limit: Rect | None) -> Area | None:
        # Most characters have the same one as the character before.
        if limit != self._limit:
            self._limit = limit
            self._clip = None if limit is None else self._frame.place(limit)
            # Most producers limit the drawing to the page, which hides nothing more than the page does.
            if self._clip is not None and self._clip.contains(self._frame.area):
                self._clip = None
        return self._clip


def _list_parts(container: LTContainer[Any]) -> Iterator[Operand]:
    """Returns the objects of a page, with those that are in its forms."""
    for part in container:
        if isinstance(part, LTContainer):
            yield from _list_parts(part)
        else:
            yield part


def _find_box(part: Operand, scale: GlyphScale) -> Rect:
    """Returns the box of a character, for which pdfminer.six takes the size that the font states."""
    if scale.height == 1:
        box: Rect = part.bbox
        return box
    string = part.drawn_string
    bottom = scale.descent * string.font_size + string.rise
    top = bottom + scale.height * string.font_size
    return apply_matrix_rect(part.matrix, (0, bottom, part.adv, top))


def _is_blank(text: str) -> bool:
    """Tells whether a text is whitespace; Python also calls some control characters whitespace."""
    if text.strip() or not text:
        return False
    others = set(text).difference(WHITESPACE)
    return "Cc" not in map(category, others)


def _is_behind(space: Character, letter: Character) -> bool:
    across = abs(space.start - letter.end)
    down = abs(space.baseline - letter.baseline)
    is_near = max(across, down) <= SPACE_REACH * letter.em
    is_large = space.em > LARGEST_SPACE * letter.em
    return is_near and not is_large and space.angle == letter.angle


def _read_letter(part: Operand, character: Character, place: Point) -> Letter:
    start, baseline = place
    string = part.drawn_string
    return Letter(
        character.text,
        part.code,
        string.font.letters,
        character.angle,
        start,
        baseline,
        size=min(character.size, character.em),
        width=character.end - character.start,
        font=part.fontname,
        line=string.line,
        string=string.string,
        is_drawing=string.is_drawing,
        checked_size=max(string.stated_size, character.size),
        has_width=part.has_width,
    )


# A document has only a few fonts, and all letters of one then share the same name.
@lru_cache
def _read_font_name(name: str) -> str:
    """Leaves out the mark of a font of which the file has only a part, such as "ABCDEF+Inter-Bold"."""
    mark, _, rest = name.partition("+")
    is_part = len(mark) == PART_MARK and mark.isupper()
    return rest if is_part else name


def _read_shape(part: Operand, position: int, area: Area) -> Shape:
    return Shape(position, area, _convert_colour(part.non_stroking_color), is_rectangle=part.is_single_rectangle)


def _read_colour(part: Operand) -> Colour | None:
    state = part.graphicstate
    space, colour = state.ncs, state.ncolor
    if part.drawn_string.render_mode in STROKE_MODES:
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
