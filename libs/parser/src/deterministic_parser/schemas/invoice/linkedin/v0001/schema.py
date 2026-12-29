"""Reads the invoices of LinkedIn.

From top to bottom: the title, two rows of labels with their values, the buyer beside a box, the table and the totals.
The notes have the last page for themselves. The title and the footer are the same on every page. Nothing but the
amount, the headers of the table and the totals is always there.

The distances in the layout are fixed, but not the columns of the table. So a text that comes between two parts moves
the next one, or stands where nothing can be.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.linkedin.v0001.header import read_top
from deterministic_parser.schemas.invoice.linkedin.v0001.items import read_table
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.linkedin.v0001.model import LinkedinInvoice
from deterministic_parser.schemas.invoice.linkedin.v0001.notes import read_notes
from deterministic_parser.schemas.invoice.linkedin.v0001.seller import read_seller
from deterministic_parser.schemas.invoice.linkedin.v0001.sheets import claim_repeated, find_sheets
from deterministic_parser.schemas.invoice.linkedin.v0001.table import RowFinder, find_parts
from deterministic_parser.schemas.invoice.linkedin.v0001.totals import find_totals, read_totals
from deterministic_parser.schemas.sums import ZERO, compare

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Splits the pages, and reads the totals first, because their currency is that of all other amounts."""
    sheets = find_sheets(document)
    *main, last = sheets
    claim_repeated(document, sheets)
    read_seller(document, sheets[0])
    read_notes(document, last)
    totals = find_totals(sheet.body for sheet in main)
    finder = RowFinder(find_parts(main, totals[0].label))
    currency, amounts = read_totals(document, totals)
    if currency is None:
        return
    amount = read_top(document, main, finder.parts[0].headers.line, currency)
    if amount is not None:
        _check_top(document, amount, amounts.get("total", ZERO), currency.decimals)
    if finder.is_placed(totals[0].label):
        read_table(document, finder, currency, amounts)


def _check_top(document: Document, amount: Decimal, total: Decimal, decimals: int) -> None:
    for mistake in compare(("The amount at the top is", amount), ("the total is", total), decimals):
        document.warn(*mistake)


SCHEMA = Schema(model=LinkedinInvoice, read=read, labels=LABELS)
