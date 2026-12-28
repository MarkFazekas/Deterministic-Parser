"""Turns the coordinates of a PDF into ours."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from pdfminer.pdftypes import list_value, num_value
from pdfminer.utils import apply_matrix_rect

from deterministic_parser.result import Box

if TYPE_CHECKING:
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix, Rect


@dataclass(frozen=True, slots=True)
class Frame:
    """The visible part of a page, in the coordinates that pdfminer.six gives to the objects of the page."""

    to_page: Matrix
    left: float
    bottom: float
    right: float
    top: float

    @property
    def box(self) -> Box:
        """The whole visible part."""
        return Box(left=0, top=0, right=self.right - self.left, bottom=self.top - self.bottom)

    def place(self, rectangle: Rect) -> Box:
        """Moves a rectangle to coordinates that count from the top left corner."""
        x0, y0, x1, y1 = rectangle
        return Box(left=x0 - self.left, top=self.top - y1, right=x1 - self.left, bottom=self.top - y0)

    def place_raw(self, rectangle: object) -> Box:
        """Places a rectangle that is written in the PDF and does not come from pdfminer.six."""
        x0, y0, x1, y1 = (float(num_value(number)) for number in list_value(rectangle))
        return self.place(apply_matrix_rect(self.to_page, (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))))


def find_frame(page: PDFPage) -> Frame:
    """Finds the visible part of a page: the crop box, as far as it is inside the media box."""
    x0, y0, x1, y1 = page.mediabox
    # The same matrices as in pdfminer.six.
    turned: dict[int, Matrix] = {
        90: (0, -1, 1, 0, -y0, x1),
        180: (-1, 0, 0, -1, x1, y1),
        270: (0, 1, -1, 0, y1, -x0),
    }
    matrix = turned.get(page.rotate, (1, 0, 0, 1, -x0, -y0))
    media = apply_matrix_rect(matrix, page.mediabox)
    crop = apply_matrix_rect(matrix, page.cropbox)
    left, bottom = max(media[0], crop[0]), max(media[1], crop[1])
    right, top = min(media[2], crop[2]), min(media[3], crop[3])
    if left >= right or bottom >= top:
        left, bottom, right, top = media
    return Frame(matrix, left, bottom, right, top)
