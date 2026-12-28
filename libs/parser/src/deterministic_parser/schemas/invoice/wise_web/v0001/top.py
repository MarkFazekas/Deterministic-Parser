"""Reads what is above the table: the title and a grid of six labels with their texts."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.invoice.wise_web.v0001.check import find_label_rows, is_same_place
from deterministic_parser.schemas.invoice.wise_web.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.wise_web.v0001.lines import take_lines
from deterministic_parser.schemas.spacing import drop_crowded

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table

# As a part of the usual font size.
LARGEST_LABEL = 0.95


class Entry(NamedTuple):
    """A label of the grid with the field that stands below it."""

    name: str
    label: Label
    convert: Callable[[str], str | date | None] = str
    # A long number or name goes on in the next line, so text below it cannot be told from it.
    most_lines: int | None = None


TITLE = Label("title", "Invoice")
FIRST_ROW = (
    Entry("invoice_number", Label("invoice number", "INVOICE NUMBER")),
    Entry("issue_date", Label("issue date", "DATE OF ISSUE"), parse_date, most_lines=1),
    Entry("due_date", Label("due date", "DUE DATE"), parse_date, most_lines=1),
)
SECOND_ROW = (
    Entry("buyer", Label("buyer", "BILLED TO")),
    Entry("seller", Label("seller", "FROM")),
    Entry("purchase_order", Label("purchase order", "PURCHASE ORDER")),
)
ENTRIES = FIRST_ROW + SECOND_ROW
TOP_LABELS = (TITLE, *(entry.label for entry in ENTRIES))

# The labels of a row on the page, from left to right.
Labels = dict[Entry, "Text"]


class Top(NamedTuple):
    """The labels above the table: the title, if there is one, and two rows."""

    title: Text | None
    first: Text
    second: Text

    @property
    def labels(self) -> list[Text]:
        """The single labels."""
        title = self.title.cells if self.title else ()
        return [*title, *self.first.cells, *self.second.cells]


def read_top(document: Document, table: Table, pages: Sequence[Text]) -> Top:
    """Reads the title and the grid, and returns their labels. The place of each label says what it is."""
    first_page = pages[0]
    first, second = _find_labels(first_page, table)
    title = _read_title(document, first_page.within(bottom=first.top), first)
    between = first_page.within(top=first.bottom, bottom=second.top)
    first_labels = dict(zip(FIRST_ROW, first.cells, strict=True))
    _read_row(document, table, first_labels, [between])
    # Long texts may push the table to a later page.
    header = table.header
    *regions, last = pages[: header.page]
    regions.append(last.within(bottom=header.top))
    regions[0] = regions[0].within(top=second.bottom)
    second_labels = dict(zip(SECOND_ROW, second.cells, strict=True))
    _read_row(document, table, second_labels, regions)
    return Top(title, first, second)


def _find_labels(first_page: Text, table: Table) -> tuple[Text, Text]:
    rows = find_label_rows(first_page)
    # Without the smaller print, a row of texts could be taken for a row of labels.
    limit = LARGEST_LABEL * table.size
    if rows is None or rows[0].size > limit:
        message = "The labels above the table cannot be told from the other text"
        raise SchemaError(message)
    return rows


def _read_title(document: Document, above: Text, labels: Text) -> Text | None:
    edge, size = labels.left, labels.size
    aligned = [cell for cell in above.cells if is_same_place(cell.left, edge, size)]
    if not aligned:
        return None
    document.label_by_place(aligned[-1], TITLE)
    return aligned[-1]


def _read_row(document: Document, table: Table, labels: Labels, regions: Iterable[Text]) -> None:
    """Reads the texts below three labels. Text of another size does not belong to them."""
    lefts = [label.left for label in labels.values()]
    # All columns are equally wide. What is right of the last one does not belong to the grid.
    width = lefts[1] - lefts[0]
    usual = list(map(table.take_usual_text, regions))
    for entry, label in labels.items():
        if document.label_by_place(label, entry.label):
            left, right = label.left, label.left + width
            lines = [line for region in usual for line in take_lines(region, left, right)]
            lines = drop_crowded(table.take_connected(lines))[: entry.most_lines]
            # The user types the seller and the buyer below their labels, nearly always with a line such as "Tax ID: 17",
            # and samples have even labels of the layout there. So neither is a reason for a doubt, as it is for
            # `read_free_text`.
            document.data.read(entry.name, *lines, convert=entry.convert)
