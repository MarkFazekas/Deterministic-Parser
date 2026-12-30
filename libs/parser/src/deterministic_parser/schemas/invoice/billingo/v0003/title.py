"""Reads the title, the kind of the document and its number.

The kind decides what the document is worth: a proforma is no invoice. So only a known wording of the title says it, and
nothing else ever does.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.codes import CODE, fits
from deterministic_parser.schemas.invoice.billingo.titles import CONTRADICTION, read_number, read_title
from deterministic_parser.schemas.invoice.billingo.v0003 import labels

if TYPE_CHECKING:
    from collections.abc import Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.billingo.v0003.pages import Page

PROFORMA = "proforma"
KINDS: Mapping[Label, str] = MappingProxyType({labels.INVOICE: "invoice", labels.PROFORMA: PROFORMA})
# A line of the number ends before this edge, with a logo beside it or without one.
NUMBER_RIGHT = 556.3
PREFIX = "[0-9A-Z]+(?:-[0-9A-Z]+)*"
# A number can have spaces around its slash. That of an invoice has a year behind it, and that of a proforma has none.
PLAIN_NUMBER = f"{PREFIX} / [0-9]{{4,}}"
YEAR_NUMBER = f"(?:{PREFIX}(?:-| / ))?20[0-9]{{2}}-[0-9]+"
DOCUMENT_NUMBER = f"{CODE}|{PLAIN_NUMBER}|{YEAR_NUMBER}"


def read_heading(document: Document, page: Page) -> tuple[str | None, str]:
    """Reads the title and the number, and returns the kind of the document, if the title says it, and the number."""
    kind = read_title(document, page.title, KINDS)
    number = read_number(document, page.number, DOCUMENT_NUMBER, NUMBER_RIGHT - page.title.left)
    return kind, number


def check_kind(document: Document, kind: str, number: str, total: Decimal) -> None:
    """Warns if another part does not fit the kind. It is no proof, so the kind stays as it is printed."""
    start = f'The title says that this is of the kind "{kind}", but'
    other_form = YEAR_NUMBER if kind == PROFORMA else PLAIN_NUMBER
    if fits(other_form, number):
        document.warn(CONTRADICTION, f'{start} its number is "{number}".')
    if total < 0:
        document.warn(CONTRADICTION, f"{start} its total is {total}.")
