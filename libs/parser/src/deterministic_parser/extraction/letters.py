"""A letter and how it lies beside the same letter, which may be a neighbour or a repetition."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.extraction.validity import is_valid

if TYPE_CHECKING:
    from deterministic_parser.extraction.unnamed import FontLetters

# In units of the font size. A repetition is at most this far away, in both directions.
SAME_PLACE = 0.1
# From here on nothing looks like a repetition.
OTHER_PLACE = 0.2
SAME_BASELINE = 0.02
SAME_SIZE = 0.01
# In units of the width of the letter: real neighbours are further apart, however tight the text is set.
OVERLAP = 0.5
# A letter that directly follows its twin needs more to be a repetition, because it may also be a neighbour.
CLEAR_OVERLAP = 0.25
# PDFium leaves out a letter that is nearer than this to the same one, in units of the size that the font states.
LEFT_OUT = 0.07
# For numbers that were rounded in different ways.
MARGIN = 0.001
# How far it is from one letter to another, along the line and across it.
type Shift = tuple[float, float]


class Letter(NamedTuple):
    """A letter, the way in which it is drawn, and its place when the page is turned until its text is horizontal."""

    text: str
    # The number that the string states for it, and its font, of which another one may have the same name. Without a
    # valid Unicode value only both together tell two letters apart.
    code: int
    font_letters: FontLetters
    angle: int
    start: float
    baseline: float
    # In the direction in which the letter is smaller, if the text is condensed or stretched.
    size: float
    width: float
    font: str
    # Strings on the same line follow each other without a new start, so none of them repeats another one.
    line: int
    string: int
    # A Type 3 font draws its letters with commands and may state any size for them.
    is_drawing: bool
    # PDFium goes by the size that the font states. This one is never smaller.
    checked_size: float
    # Without a width all letters of a string seem to be at the same place.
    has_width: bool

    @property
    def reach(self) -> float:
        """How far another letter can be away that has to be compared with this one."""
        return max(OTHER_PLACE * self.size, LEFT_OUT * self.checked_size) + MARGIN

    def looks_like(self, other: Letter) -> bool:
        """Tells whether both have the same font and size."""
        if self.font != other.font:
            return False
        return abs(self.size - other.size) <= SAME_SIZE * self.size

    def has_glyph_of(self, other: Letter) -> bool:
        """Tells whether both are the same glyph of the same font."""
        return self.font_letters is other.font_letters and self.code == other.code

    def measure_shift(self, other: Letter) -> Shift:
        """Returns how far it is from another letter, along the line and across it."""
        return self.start - other.start, self.baseline - other.baseline

    def is_level_with(self, other: Letter) -> bool:
        """Tells whether both stand on the same line."""
        return abs(self.baseline - other.baseline) <= SAME_BASELINE * self.size

    def is_near(self, other: Letter) -> bool:
        """Tells whether it is so close to another letter that one of them may repeat the other one."""
        limit = OTHER_PLACE * max(self.size, other.size)
        distances = map(abs, self.measure_shift(other))
        return max(distances) <= limit and not self.is_beside(other)

    def may_be_left_out(self, other: Letter) -> bool:
        """Tells whether PDFium may take it for a repetition of another letter; it does not look at the line."""
        limit = LEFT_OUT * max(self.checked_size, other.checked_size)
        distances = map(abs, self.measure_shift(other))
        return max(distances) <= limit

    def is_beside(self, other: Letter) -> bool:
        """Tells whether it is certainly the neighbour of another letter."""
        is_same_line = self.line == other.line
        if is_same_line and not self.can_be_placed_with(other):
            return True
        # An accent may have no width.
        width = min(self.width, other.width) or self.size
        overlap = CLEAR_OVERLAP if is_same_line else OVERLAP
        distance = abs(self.start - other.start)
        return self.is_level_with(other) and distance > overlap * width + MARGIN

    def can_be_placed_with(self, other: Letter) -> bool:
        """Tells whether the places of both are known."""
        return self.has_width and other.has_width

    def is_repetition_of(self, other: Letter, *, is_next: bool) -> bool:
        """Tells whether it certainly repeats another letter; `is_next` if no letter was drawn between them."""
        if self.line == other.line or not self.can_be_placed_with(other):
            return False
        limit = SAME_PLACE * self.size
        across, down = map(abs, self.measure_shift(other))
        if is_next and self.width and self.is_level_with(other):
            limit = min(limit, CLEAR_OVERLAP * self.width)
        distance = max(across, down) - MARGIN
        is_same = self.has_glyph_of(other) or is_valid(self.text)
        # The size of letters that are drawn with commands is only an estimate.
        is_comparable = is_same and self.looks_like(other) and not self.is_drawing
        return is_comparable and distance <= limit
