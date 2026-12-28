"""Reads the invoices of Acme: a title, two labels over their blocks, a table, totals, and a notice at the end."""

from decimal import Decimal

from deterministic_parser.schema import Columns, Document, Label, Schema, Text
from pydantic import BaseModel

from tiny_schemas.invoice.document_type import Invoice

NUMBER = Label("invoice number", "Invoice number", "Invoice No.")
BUYER = Label("buyer", "Bill to")
DESCRIPTION = Label("description", "Description")
AMOUNT = Label("amount", "Amount")
TOTALS = (
    ("subtotal", Label("subtotal", "Subtotal")),
    ("discount", Label("discount", "Discount")),
    ("total", Label("total", "Total")),
)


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
    page = document.pages[0]
    document.fixed_text(page, "INVOICE")
    document.fixed_text(page, "Acme Ltd - office supplies")
    header = next(line for line in page.lines if line.find_words(DESCRIPTION))
    read_blocks(document, page.within(bottom=header.top))
    read_table(document, header, page.within(top=header.bottom))


def read_blocks(document: Document, top: Text) -> None:
    """Reads the text under the two labels, which are on the first line with two parts, so their places are certain."""
    lines_with_parts = (line for line in top.lines if len(line.cells) > 1)
    labels = next(lines_with_parts)
    number, buyer = labels.cells
    document.label_by_place(number, NUMBER)
    document.label_by_place(buyer, BUYER)
    blocks = top.within(top=labels.bottom)
    document.data.read("invoice_number", blocks.within(right=buyer.left))
    document.data.read("buyer", blocks.within(left=buyer.left))


def read_table(document: Document, header: Text, lines: Text) -> None:
    """Reads the items, the totals in the same column, and the notice below the last amount."""
    columns = Columns(header, "description", "amount")
    for cell, label in zip(header.cells, (DESCRIPTION, AMOUNT), strict=True):
        document.label_by_place(cell, label)
    amounts = columns.split(lines)["amount"]
    for line in lines.within(bottom=amounts.bottom).lines:
        cells = columns.split(line)
        if cells["description"]:
            row = document.data.add_row("items")
            row.read("description", cells["description"])
            row.read("amount", cells["amount"], convert=Decimal)
        else:
            read_total(document, line, cells["amount"])
    document.variable_text("notice", lines.within(top=amounts.bottom))


def read_total(document: Document, line: Text, amount: Text) -> None:
    """Reads one of the totals. Each of them may be missing, so only its wording says what it is."""
    wording = line.within(right=amount.left)
    for name, label in TOTALS:
        if document.label(wording, label):
            document.data.read(name, amount, convert=Decimal)


TOTAL_LABELS = tuple(label for _, label in TOTALS)
LABELS = (NUMBER, BUYER, DESCRIPTION, AMOUNT, *TOTAL_LABELS)
SCHEMA = Schema(model=AcmeInvoice, read=read, labels=LABELS)
