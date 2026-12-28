"""Reads what is above the table: the title and a grid of six labels with their texts."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.invoice.wise_web.v0001.amounts import parse_date, read_if_clear
from deterministic_parser.schemas.invoice.wise_web.v0001.check import find_label_rows, is_same_place

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table

# As a part of the usual font size.
LARGEST_LABEL = 0.95
TITLE = Label("title", "Invoice")
FIRST_ROW = (
    Label("invoice number", "INVOICE NUMBER"),
    Label("issue date", "DATE OF ISSUE"),
    Label("due date", "DUE DATE"),
)
SECOND_ROW = (
    Label("buyer", "BILLED TO"),
    Label("seller", "FROM"),
    Label("purchase order", "PURCHASE ORDER"),
)


def read_top(document: Document, table: Table) -> None:
    """Reads the title and the grid. The place of each label says what it is."""
    first_page = document.pages[0]
    first, second = _find_labels(first_page, table)
    _read_title(document, first_page.within(bottom=first.top), first)
    _read_labels(document, first, FIRST_ROW)
    between = first_page.within(top=first.bottom, bottom=second.top)
    _read_first_row(document, first, between, table)
    _read_labels(document, second, SECOND_ROW)
    _read_second_row(document, second, table)


def _find_labels(first_page: Text, table: Table) -> tuple[Text, Text]:
    rows = find_label_rows(first_page)
    # Without the smaller print, a row of texts could be taken for a row of labels.
    limit = LARGEST_LABEL * table.size
    if rows is None or rows[0].size > limit:
        message = "The labels above the table cannot be told from the other text"
        raise SchemaError(message)
    return rows


def _read_title(document: Document, above: Text, labels: Text) -> None:
    edge, size = labels.left, labels.size
    aligned = [cell for cell in above.cells if is_same_place(cell.left, edge, size)]
    if aligned:
        document.label_by_place(aligned[-1], TITLE)


def _read_labels(document: Document, row: Text, labels: tuple[Label, ...]) -> None:
    for text, label in zip(row.cells, labels, strict=True):
        document.label_by_place(text, label)


def _read_first_row(document: Document, labels: Text, below: Text, table: Table) -> None:
    number, issue_date, due_date = _split_columns(labels, below, table)
    document.data.read("invoice_number", number)
    read_if_clear(document.data, "issue_date", issue_date, parse_date)
    read_if_clear(document.data, "due_date", due_date, parse_date)


def _read_second_row(document: Document, labels: Text, table: Table) -> None:
    """Reads the longer texts, which may push the table to a later page."""
    header = table.header
    *regions, last = document.pages[: header.page]
    regions.append(last.within(bottom=header.top))
    regions[0] = regions[0].within(top=labels.bottom)
    parts = (_split_columns(labels, region, table) for region in regions)
    columns = tuple(zip(*parts, strict=True))
    buyer, seller, purchase_order = columns
    document.data.read("buyer", *buyer)
    document.data.read("seller", *seller)
    document.data.read("purchase_order", *purchase_order)


def _split_columns(labels: Text, below: Text, table: Table) -> list[Text]:
    """Returns the text below each of the three labels, without text of another size."""
    lefts = [cell.left for cell in labels.cells]
    # All columns are equally wide. What is right of the last one does not belong to the grid.
    width = lefts[-1] - lefts[-2]
    lefts.append(lefts[-1] + width)
    usual = below.pick(filter(table.has_same_size, below.cells))
    edges = pairwise(lefts)
    return [usual.within(left=left, right=right) for left, right in edges]
