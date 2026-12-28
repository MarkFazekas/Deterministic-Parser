"""Turns the coordinates of a PDF into ours, which count from the top left corner of the visible part of the page."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple

from pdfminer.pdftypes import list_value, num_value
from pdfminer.utils import apply_matrix_rect

from deterministic_parser.result import Box

if TYPE_CHECKING:
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix, Rect


class Area(NamedTuple):
    """A rectangle in our coordinates."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def box(self) -> Box:
        """The same for a result."""
        return Box(left=self.left, top=self.top, right=self.right, bottom=self.bottom)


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
        return Area(0, 0, self.right - self.left, self.top - self.bottom)

    def place(self, rectangle: Rect) -> Area:
        """Moves a rectangle."""
        left, bottom, right, top = rectangle
        return Area(left - self.left, self.top - top, right - self.left, self.top - bottom)

    def place_raw(self, rectangle: object) -> Area:
        """Places a rectangle that is written in the PDF and does not come from pdfminer.six."""
        corners = [float(num_value(number)) for number in list_value(rectangle)]
        # Any two opposite corners are allowed.
        left, right = sorted(corners[::2])
        bottom, top = sorted(corners[1::2])
        return self.place(apply_matrix_rect(self.to_page, (left, bottom, right, top)))


def find_frame(page: PDFPage) -> Frame:
    """Finds the visible part of a page: the crop box, as far as it is inside the media box."""
    matrix = _find_matrix(page)
    media = apply_matrix_rect(matrix, page.mediabox)
    crop = apply_matrix_rect(matrix, page.cropbox)
    lower = [max(corner) for corner in zip(media[:2], crop[:2], strict=True)]
    upper = [min(corner) for corner in zip(media[2:], crop[2:], strict=True)]
    is_empty = any(start >= end for start, end in zip(lower, upper, strict=True))
    return Frame(matrix, *(media if is_empty else (*lower, *upper)))


def _find_matrix(page: PDFPage) -> Matrix:
    """Returns the matrix with which pdfminer.six turns the page."""
    left, bottom, right, top = page.mediabox
    turned: dict[int, Matrix] = {
        90: (0, -1, 1, 0, -bottom, right),
        180: (-1, 0, 0, -1, right, top),
        270: (0, 1, -1, 0, top, -left),
    }
    return turned.get(page.rotate, (1, 0, 0, 1, -left, -bottom))
