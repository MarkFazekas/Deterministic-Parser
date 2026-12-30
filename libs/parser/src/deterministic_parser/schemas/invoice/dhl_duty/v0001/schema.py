"""Reads the invoices of a carrier for duty and import VAT, in any language.

Everything has a fixed place on the only page, and only the number of the items and of the VAT rates varies. So each text is
taken from its place, and one at another place stays a leftover, as everything on a second page does.

The originals are in another language than the samples. If any label is known, each of them must be. If none is, the places,
the forms of the values and the sums must tell what each text is.

The bars of the three barcodes are drawings, which a schema does not see. The text below each of them is compared with what
it repeats.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.dhl_duty.v0001.amounts import find_amounts, read_amounts
from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims, split_end
from deterministic_parser.schemas.invoice.dhl_duty.v0001.closing import read_closing
from deterministic_parser.schemas.invoice.dhl_duty.v0001.head import read_head
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.dhl_duty.v0001.missing import warn_about_missing
from deterministic_parser.schemas.invoice.dhl_duty.v0001.model import DhlDutyData
from deterministic_parser.schemas.invoice.dhl_duty.v0001.parties import find_buyer, read_parties
from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import Sheet
from deterministic_parser.schemas.invoice.dhl_duty.v0001.sum_check import Sums, find_mistakes
from deterministic_parser.schemas.invoice.dhl_duty.v0001.tables import ITEMS, RATES, find_rows, read_rows

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.amounts import Amounts


def read(document: Document) -> None:
    """Finds all labels first, because together they tell whether the language is known."""
    sheet = Sheet(document.pages[0])
    buyer = find_buyer(sheet)
    amounts = find_amounts(sheet)
    billing = split_end(sheet.find("billing"))
    labels = [titled.label for titled in (buyer.tax_number, billing) if titled]
    labels += amounts.list_labels()
    claims = Claims(document, sheet, (sheet.find("title"), *labels))
    read_head(claims)
    read_parties(claims, buyer)
    _read_amounts(claims, amounts)
    read_closing(claims, billing)
    warn_about_missing(claims)


def _read_amounts(claims: Claims, amounts: Amounts) -> None:
    """Reads the tables and the other amounts.

    In an unknown language they are read only if the sums prove what each of them is.
    """
    items = find_rows(claims.sheet, ITEMS)
    rates = find_rows(claims.sheet, RATES)
    is_proved = False
    if items.are_all and rates.are_all and amounts.can_be_added:
        sums = Sums(items.numbers, rates.numbers, amounts.numbers)
        mistakes = list(find_mistakes(sums))
        is_proved = amounts.are_all and sums.has_proof and not mistakes
        for code, message in mistakes:
            claims.document.warn(code, message)
    if is_proved or not claims.is_foreign:
        read_rows(claims, ITEMS, items.rows)
        read_rows(claims, RATES, rates.rows)
        read_amounts(claims, amounts)


SCHEMA = Schema(model=DhlDutyData, read=read, labels=LABELS)
