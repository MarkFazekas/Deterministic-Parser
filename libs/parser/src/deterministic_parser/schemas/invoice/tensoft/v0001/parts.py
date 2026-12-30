"""Finds all parts of a document, before any of them is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import find_boxes, split_field
from deterministic_parser.schemas.invoice.tensoft.v0001.check import find_party_labels, find_title
from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import find_sheet
from deterministic_parser.schemas.invoice.tensoft.v0001.table import find_body

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import Boxes
    from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import Sheet
    from deterministic_parser.schemas.invoice.tensoft.v0001.table import Body


class Parts(NamedTuple):
    """The parts of a document."""

    title: Text
    boxes: Boxes
    sheets: Sequence[Sheet]
    body: Body

    def list_labels(self) -> Iterator[Text]:
        """Lists all texts that can be labels. The note is free text, in which such a word is no sign of a language."""
        yield self.title
        yield from self.boxes.labels
        yield from self.boxes.seller.list_labels()
        yield from self.boxes.buyer.list_labels()
        for sheet in self.sheets:
            yield from (entry.label for entry in sheet.terms)
            yield from sheet.header
        for row in self.body.rows:
            yield from (split_field(line).label for line in row.identifier[:1])
        yield from self.body.list_labels()


def find_parts(pages: Sequence[Text]) -> Parts:
    """Finds the parts. A page without a complete header stays a leftover, unless it is the first one."""
    first_page = pages[0]
    title = find_title(first_page)
    labels = find_party_labels(first_page)
    first_sheet = find_sheet(first_page)
    if title is None or labels is None or first_sheet is None:
        message = "The first page has no title, or no complete row of dates with a table below it"
        raise SchemaError(message)
    others = map(find_sheet, pages[1:])
    sheets = (first_sheet, *filter(None, others))
    region = first_sheet.top.within(top=labels[0].bottom)
    return Parts(title, find_boxes(labels, region), sheets, find_body(sheets))
