"""Turns the coordinates of a PDF into ours, which count from the top left corner of the visible part of the page."""

from dataclasses import dataclass
from functools import lru_cache
from math import atan2, cos, degrees, hypot, radians, sin
from typing import TYPE_CHECKING, NamedTuple

from pdfminer.pdftypes import list_value, num_value
from pdfminer.utils import apply_matrix_pt, apply_matrix_rect

from deterministic_parser.result import Box

if TYPE_CHECKING:
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix, Point, Rect

    from deterministic_parser.extraction.records import Character

FULL_TURN = 360


class Area(NamedTuple):
    """A rectangle in our coordinates."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        """The distance from the left to the right."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """The distance from the top to the bottom."""
        return self.bottom - self.top

    @property
    def is_empty(self) -> bool:
        """Tells whether nothing fits in."""
        return self.left >= self.right or self.top >= self.bottom

    @property
    def box(self) -> Box:
        """The same for a result."""
        return Box.model_validate(self._asdict())

    def join(self, other: Area) -> Area:
        """Returns the smallest rectangle around both."""
        return Area(
            left=min(self.left, other.left),
            top=min(self.top, other.top),
            right=max(self.right, other.right),
            bottom=max(self.bottom, other.bottom),
        )

    def widen(self, distance: float) -> Area:
        """Moves all edges outwards."""
        return Area(
            left=self.left - distance,
            top=self.top - distance,
            right=self.right + distance,
            bottom=self.bottom + distance,
        )

    def move(self, across: float, down: float) -> Area:
        """Returns the same rectangle at another place."""
        return Area(
            left=self.left + across,
            top=self.top + down,
            right=self.right + across,
            bottom=self.bottom + down,
        )

    def contains(self, character: Character | Area) -> bool:
        """Tells whether the whole character is inside."""
        is_inside_across = self.left <= character.left and character.right <= self.right
        return is_inside_across and self.top <= character.top and character.bottom <= self.bottom

    def is_apart(self, character: Character | Area) -> bool:
        """Tells whether the whole character is outside."""
        is_apart_across = character.right < self.left or character.left > self.right
        return is_apart_across or character.bottom < self.top or character.top > self.bottom


@dataclass(frozen=True, slots=True)
class Frame:
    """The visible part of a page, in the coordinates that pdfminer.six gives to the objects of the page."""

    to_page: Matrix
    left: float
    bottom: float
    right: float
    top: float

    @property
    def area(self) -> Area:
        """The whole visible part."""
        return self.place((self.left, self.bottom, self.right, self.top))

    def place(self, rectangle: Rect) -> Area:
        """Moves a rectangle."""
        left, bottom, right, top = rectangle
        return Area(
            left=left - self.left,
            top=self.top - top,
            right=right - self.left,
            bottom=self.top - bottom,
        )

    def place_raw(self, rectangle: object) -> Area:
        """Places a rectangle that is written in the PDF and does not come from pdfminer.six."""
        corners = [num_value(number) for number in list_value(rectangle)]
        # Any two opposite corners are allowed.
        left, right = sorted(corners[::2])
        bottom, top = sorted(corners[1::2])
        return self.place(apply_matrix_rect(self.to_page, (left, bottom, right, top)))

    def place_point(self, point: Point) -> Point:
        """Moves a point."""
        across, up = point
        return across - self.left, self.top - up

    def place_raw_point(self, point: Point) -> Point:
        """Moves a point that does not come from pdfminer.six."""
        return self.place_point(apply_matrix_pt(self.to_page, point))


class Direction(NamedTuple):
    """The direction in which a text runs."""

    # In whole degrees.
    angle: int
    stretch: float

    @classmethod
    def measure(cls, matrix: Matrix, sign: float) -> Direction:
        """Reads it from the matrix of a character; a negative font size turns it round."""
        return _measure_direction(matrix[0] * sign, matrix[1] * sign)

    def turn(self, across: float, down: float) -> tuple[float, float]:
        """Returns the start and the baseline of a character in the page that is turned until its text is horizontal."""
        if not self.angle:
            return across, down
        angle = radians(self.angle)
        start = across * cos(angle) - down * sin(angle)
        baseline = down * cos(angle) + across * sin(angle)
        return start, baseline


# Nearly all characters of a document have one of a few directions.
@lru_cache
def _measure_direction(across: float, up: float) -> Direction:
    angle = round(degrees(atan2(up, across)))
    return Direction(angle % FULL_TURN, hypot(across, up))


def find_frame(page: PDFPage) -> Frame:
    """Finds the visible part of a page: the crop box, as far as it is inside the media box."""
    matrix = _find_matrix(page)
    media = apply_matrix_rect(matrix, page.mediabox)
    crop = apply_matrix_rect(matrix, page.cropbox)
    frame = Frame(
        matrix,
        left=max(media[0], crop[0]),
        bottom=max(media[1], crop[1]),
        right=min(media[2], crop[2]),
        top=min(media[3], crop[3]),
    )
    is_empty = frame.left >= frame.right or frame.bottom >= frame.top
    return Frame(matrix, *media) if is_empty else frame


def _find_matrix(page: PDFPage) -> Matrix:
    """Returns the matrix with which pdfminer.six turns the page."""
    left, bottom, right, top = page.mediabox
    upright = (1, 0, 0, 1, -left, -bottom)
    turned: dict[int, Matrix] = {
        90: (0, -1, 1, 0, -bottom, right),
        180: (-1, 0, 0, -1, right, top),
        270: (0, 1, -1, 0, top, -left),
    }
    return turned.get(page.rotate, upright)
