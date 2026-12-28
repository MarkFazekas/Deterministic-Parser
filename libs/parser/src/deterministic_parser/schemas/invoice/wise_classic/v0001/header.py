"""Finds the header of the table and the title beside it, from which all other places are measured."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import WRAPPED, is_at
from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import LARGE, SAME_EDGE, Frame
from deterministic_parser.schemas.invoice.wise_classic.v0001.words import COLUMN_GAP, split_at_gaps
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

COLUMN_COUNT = 4
# Words of two columns may be so near to each other that they look like one cell.
FEWEST_CELLS = 3
# From the last line of the header to the title.
TITLE_DISTANCE = (0.8, 0.3)
# The space above and below the content of each page, in points. The banner and the lines of a browser stand in it.
MARGINS = (56.7, 56.7)


class Header(NamedTuple):
    """The header of the table: its lines, and the label of each column, which may take two lines."""

    lines: Sequence[Text]
    labels: Sequence[Text]
    # What the last line has of each label.
    ends: Sequence[Text]
    title: Text

    @property
    def page(self) -> int:
        """The number of its page."""
        return self.title.page

    @property
    def top(self) -> float:
        """The top edge."""
        return self.lines[0].top

    @property
    def bottom(self) -> float:
        """The bottom edge."""
        return self.lines[-1].bottom

    @property
    def left(self) -> float:
        """The left edge of the descriptions."""
        return self.labels[0].left

    @property
    def rights(self) -> Sequence[float]:
        """The right edges of the columns with numbers."""
        return [label.right for label in self.labels[1:]]


def find_header(page: Text) -> Header | None:
    """Finds the line with four texts that has the title of the invoice beside it, and the line above it."""
    above: Text | None = None
    for line in page.lines:
        labels = _split_header(line)
        title = _find_title(page, labels[0]) if labels else None
        if title:
            return _complete(page, above, labels, title)
        above = line
    return None


def make_frame(header: Header, pages: Sequence[Text]) -> Frame:
    """Makes the frame that all pages have."""
    last = header.lines[-1]
    flow = TextFlow.between(pages, MARGINS, headers=_find_repeated(last, pages))
    return Frame(header.title.left, last.right, last.size, flow)


def _find_repeated(last: Text, pages: Sequence[Text]) -> list[Text]:
    """Finds the last line of the header on the pages after its first one."""
    found = []
    for page in pages[last.page :]:
        same = [line for line in page.lines if line.text == last.text]
        found.extend(same[:1])
    return found


def _split_header(line: Text) -> list[Text]:
    """Returns the four texts of a header, which has no digits."""
    if len(line.cells) < FEWEST_CELLS or _has_digits(line):
        return []
    parts = split_at_gaps(line)
    return parts if len(parts) == COLUMN_COUNT else []


def _find_title(page: Text, label: Text) -> Text | None:
    """Finds the large text left of the header, which starts a little lower."""
    size = label.size
    end = label.left - COLUMN_GAP * size
    below = page.within(top=label.top)
    beside, _ = below.cut_before(label.left)
    for line in beside.lines:
        is_near = is_at((line.top - label.top) / size, TITLE_DISTANCE)
        is_large = line.size >= LARGE * size
        if is_near and is_large and line.right <= end:
            return line
    return None


def _complete(
    page: Text,
    above: Text | None,
    labels: Sequence[Text],
    title: Text,
) -> Header:
    """Adds the line above, because the labels of narrow columns take two lines."""
    last = page.pick(labels)
    distance = (last.top - above.top) / last.size if above else 0
    if above is None or not is_at(distance, WRAPPED):
        return Header([last], labels, labels, title)
    words = [word for word in split_at_gaps(above) if not _has_digits(word)]
    whole = []
    for label in labels:
        start = [word for word in words if _is_aligned(word, label)]
        whole.append(page.pick([*start, label]))
    return Header(page.pick(whole).lines, whole, labels, title)


def _has_digits(text: Text) -> bool:
    """Tells whether a text is no label."""
    return text.search("[0-9]") is not None


def _is_aligned(word: Text, label: Text) -> bool:
    """Tells whether two words have the same left or right edge."""
    from_left = abs(word.left - label.left)
    from_right = abs(word.right - label.right)
    return min(from_left, from_right) <= SAME_EDGE * label.size
