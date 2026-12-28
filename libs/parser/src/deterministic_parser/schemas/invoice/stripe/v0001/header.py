"""Reads the header of the table, which has two lines if it says that the prices are without tax."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.frame import SMALL, SMALL_LINE
from deterministic_parser.schemas.invoice.stripe.v0001.labels import (
    AMOUNT,
    DESCRIPTION,
    QUANTITY,
    TAX_RATE,
    UNIT_PRICE,
    WITHOUT_TAX,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame, Top

NUMBER_COLUMNS = (("quantity", QUANTITY), ("unit_price", UNIT_PRICE))
TAX_COLUMN = ("tax_rate", TAX_RATE)
AMOUNT_COLUMN = ("amount", AMOUNT)
# The table has a column for the tax only if the items have a rate.
WITH_RATE = (*NUMBER_COLUMNS, TAX_COLUMN, AMOUNT_COLUMN)
WITHOUT_RATE = (*NUMBER_COLUMNS, AMOUNT_COLUMN)


class Header(NamedTuple):
    """One or two lines, the last of which has the first label, and the cells above the numbers by their names."""

    lines: Sequence[Text]
    cells: dict[str, Text]

    @property
    def last_line(self) -> Text:
        """The line from which the rows are measured."""
        return self.lines[-1]


class Sheet(NamedTuple):
    """The lines of one page, and the last line of the header above them."""

    header: Text | None
    lines: Sequence[Text]

    def leave_out(self, others: Sequence[Text]) -> Sheet:
        """Returns the page without some of its lines."""
        rest = [line for line in self.lines if line not in others]
        return Sheet(self.header, rest)


def read_header(document: Document, top: Top, lines: Sequence[Text]) -> Header:
    """Reads the labels of the columns, all of which have to be known."""
    first, *cells = top.header.cells
    above = _find_upper_line(top, lines)
    columns = WITH_RATE if len(cells) == len(WITH_RATE) else WITHOUT_RATE
    texts = [_find_label(cell, above) for cell in cells]
    labels = [label for _, label in columns]
    _read_labels(document, [first, *texts], [DESCRIPTION, *labels])
    if above:
        _read_notes(document, cells)
    header_lines = [line for line in (above, top.header) if line]
    names = [name for name, _ in columns]
    return Header(header_lines, dict(zip(names, cells, strict=True)))


def split_header(document: Document, frame: Frame, header: Header, page: Text) -> Sheet:
    """Claims the header at the top of a later page."""
    lines = page.lines
    count = len(header.lines)
    top = lines[:count]
    pairs = zip(top, header.lines, strict=False)
    are_same = [_has_same_places(frame, *pair) for pair in pairs]
    if are_same.count(True) < count:
        return Sheet(None, lines)
    for line in top:
        document.fixed_text(line, line.text)
    return Sheet(top[-1], lines[count:])


def _find_upper_line(top: Top, lines: Sequence[Text]) -> Text | None:
    """Finds the line above the one with "(excl. tax)"."""
    if top.header.find_words(WITHOUT_TAX) is None:
        return None
    small = [line for line in lines if top.frame.has_size(line, SMALL)]
    for line in small:
        if top.frame.follows(line, top.header, 1, SMALL_LINE):
            return line
    return None


def _find_label(cell: Text, above: Text | None) -> Text:
    """Returns the text of a label, which stands above "(excl. tax)"."""
    if above is None or cell.text != WITHOUT_TAX:
        return cell
    return above.within(left=cell.left, right=cell.right)


def _read_labels(document: Document, texts: Sequence[Text], labels: Sequence[Label]) -> None:
    pairs = tuple(zip(texts, labels, strict=False))
    known = [text for text, label in pairs if label.is_known(text.text)]
    if {len(known), len(texts)} != {len(labels)}:
        message = "The header of the table is not as expected"
        raise SchemaError(message)
    for text, label in pairs:
        document.label(text, label)


def _read_notes(document: Document, cells: Sequence[Text]) -> None:
    """Reads the second line of the header."""
    document.data.derive("prices_exclude_tax", answer=True)
    for cell in cells:
        document.fixed_text(cell, WITHOUT_TAX)


def _has_same_places(frame: Frame, line: Text, usual: Text) -> bool:
    """Tells whether two lines have the same cells at the same places."""
    if line.text != usual.text:
        return False
    lefts = [cell.left for cell in line.cells]
    usual_lefts = [cell.left for cell in usual.cells]
    return all(map(frame.is_same, lefts, usual_lefts, strict=False))
