"""Reads the statements of River Bank: a table that repeats its header on each page, and page numbers."""

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schema import Columns, Document, Schema, Text
from pydantic import BaseModel

from tiny_schemas.bank_statement.document_type import BankStatement

if TYPE_CHECKING:
    from collections.abc import Iterator


# The text of each column on one line of the table.
Cells = dict[str, Text]


class Booking(BaseModel):
    """A row of the table."""

    day: date
    text: str
    amount: Decimal


class RiverBankStatement(BankStatement):
    """The data of a statement of River Bank."""

    bookings: tuple[Booking, ...]


def read(document: Document) -> None:
    """Reads all pages into one list."""
    first = document.pages[0]
    document.fixed_text(first, "River Bank")
    document.fixed_text(first, "Account statement")
    document.data.read("account", first.search(r"\d{4}-\d{4}"))
    bookings: list[list[Cells]] = []
    for page in document.pages:
        for cells in read_lines(document, page):
            # A line without a date continues the booking above it, which may be on the page before.
            if cells["day"]:
                bookings.append([])
            bookings[-1].append(cells)
    for lines in bookings:
        read_booking(document, lines)


def read_lines(document: Document, page: Text) -> Iterator[Cells]:
    """Returns the lines of the table on one page, each as its cells."""
    header = next(line for line in page.lines if line.find_words("Date"))
    columns = Columns(header, "day", "text", "amount")
    document.fixed_text(header, "Date Text Amount")
    footer = page.lines[-1]
    page_count = len(document.pages)
    document.fixed_text(footer, f"Page {page.page} of {page_count}")
    table = page.within(top=header.bottom, bottom=footer.top)
    return map(columns.split, table.lines)


def read_booking(document: Document, lines: list[Cells]) -> None:
    """Reads a booking from all its lines."""
    row = document.data.add_row("bookings")
    row.read("day", lines[0]["day"], convert=date.fromisoformat)
    row.read("text", *(cells["text"] for cells in lines))
    row.read("amount", lines[0]["amount"], convert=Decimal)


SCHEMA = Schema(model=RiverBankStatement, read=read)
