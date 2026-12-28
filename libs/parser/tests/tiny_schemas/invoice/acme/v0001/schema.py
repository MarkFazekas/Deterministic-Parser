"""Reads the invoices of Acme: a title, two labels over their values, a table without borders, totals, a notice."""

from decimal import Decimal

from deterministic_parser.schema import Document, Fields, Label, Schema, Text
from pydantic import BaseModel

from tiny_schemas.invoice.document_type import Invoice

NUMBER = Label("invoice number", "Invoice number", "Invoice No.")
BUYER = Label("buyer", "Bill to")
SUBTOTAL = Label("subtotal", "Subtotal")
DISCOUNT = Label("discount", "Discount")
TOTAL = Label("total", "Total")
COLUMN_WIDTH = 200
TABLE_TOP = 200
TOTALS_TOP = 400
NOTICE_TOP = 700


class Item(BaseModel):
    """A row of the table."""

    description: str
    amount: Decimal


class AcmeInvoice(Invoice):
    """The data of an invoice of Acme."""

    buyer: str | None = None
    items: tuple[Item, ...]
    subtotal: Decimal | None = None
    discount: Decimal | None = None


def read(document: Document) -> None:
    """Reads the only page."""
    page, *_ = document.pages
    header = page.within(bottom=TABLE_TOP)
    document.fixed_text(header, "INVOICE")
    document.fixed_text(header, "Acme Ltd - office supplies")
    # The two labels are the only text on their line, so their places are certain.
    labels = next(line for line in header.lines if len(line.cells) == 2)
    for label, name, cell in zip((NUMBER, BUYER), ("invoice_number", "buyer"), labels.cells, strict=True):
        document.label_by_place(cell, label)
        column = header.within(left=cell.left - 1, right=cell.left + COLUMN_WIDTH, top=labels.bottom)
        document.data.read(name, column)
    for line in page.within(top=TABLE_TOP, bottom=TOTALS_TOP).lines:
        read_item(document.data.add_row("items"), line)
    for line in page.within(top=TOTALS_TOP, bottom=NOTICE_TOP).lines:
        read_total(document, line)
    document.variable_text("notice", page.within(top=NOTICE_TOP))


def read_item(row: Fields, line: Text) -> None:
    """Reads one line of the table."""
    description, amount = line.cells
    row.read("description", description)
    row.read("amount", amount, convert=Decimal)


def read_total(document: Document, line: Text) -> None:
    """Reads one of the totals. Each of them may be missing, so only its wording says what it is."""
    label, amount = line.cells
    for known, name in ((SUBTOTAL, "subtotal"), (DISCOUNT, "discount"), (TOTAL, "total")):
        if document.label(label, known):
            document.data.read(name, amount, convert=Decimal)


SCHEMA = Schema(model=AcmeInvoice, read=read)
