"""Reads the phone bills of a mobile operator, in any language.

The first page has the seller, the payer and the customer, the dates and the numbers, the amounts of the period and the
amount to pay. The pages behind it are an appendix: a table of items for each phone number, a summary of all numbers,
the settlement with the previous balance and the payments, and the VAT summary.

The originals are in another language than the samples. Many of their labels have an English wording too, which is always
known. All others need a known wording if the language is known. If it is not, the place, the forms of the numbers and
the dates, and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001.amounts import read_fees
from deterministic_parser.schemas.invoice.yettel.v0001.appendix import read_appendix
from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
from deterministic_parser.schemas.invoice.yettel.v0001.first_page import read_first_page
from deterministic_parser.schemas.invoice.yettel.v0001.frame import find_band, read_page_numbers, read_programs
from deterministic_parser.schemas.invoice.yettel.v0001.heads import repeat_heads
from deterministic_parser.schemas.invoice.yettel.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.yettel.v0001.language import list_labels
from deterministic_parser.schemas.invoice.yettel.v0001.model import YettelData
from deterministic_parser.schemas.invoice.yettel.v0001.values import parse_total

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Reads the first page, and then the appendix if all pages are there."""
    band = find_band(document.pages[0])
    money = parse_total(band.amount.text) if band else None
    if band is None or money is None:
        message = "The amount to pay is not a known amount of money"
        raise SchemaError(message)
    claims = Claims(document, list_labels(document, band.label), money.symbol)
    read_first_page(claims, band)
    read_programs(claims, document.pages)
    repeat_heads(claims)
    bill = read_fees(claims, money.amount)
    read_page_numbers(document)
    read_appendix(claims, bill)


SCHEMA = Schema(model=YettelData, read=read, labels=LABELS)
