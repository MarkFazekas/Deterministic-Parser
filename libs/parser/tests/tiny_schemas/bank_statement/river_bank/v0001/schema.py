"""Reads the statements of River Bank: a table that repeats its header on each page, and page numbers."""

from datetime import date
from decimal import Decimal

from deterministic_parser.schema import Document, Schema
from pydantic import BaseModel

from tiny_schemas.bank_statement.document_type import BankStatement

HEADER = ("Date", "Text", "Amount")
TABLE_TOP = 150
FOOTER_TOP = 780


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
    first, *_ = document.pages
    document.fixed_text(first, "River Bank")
    document.fixed_text(first, "Account statement")
    document.data.read("account", first.search(r"\d{4}-\d{4}"))
    for page in document.pages:
        document.fixed_text(page.within(top=FOOTER_TOP), f"Page {page.page} of {len(document.pages)}")
        header, *lines = page.within(top=TABLE_TOP, bottom=FOOTER_TOP).lines
        for wording in HEADER:
            document.fixed_text(header, wording)
        for line in lines:
            day, text, amount = line.cells
            row = document.data.add_row("bookings")
            row.read("day", day, convert=date.fromisoformat)
            row.read("text", text)
            row.read("amount", amount, convert=Decimal)


SCHEMA = Schema(model=RiverBankStatement, read=read)
