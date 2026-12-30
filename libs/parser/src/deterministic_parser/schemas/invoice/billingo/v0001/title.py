"""Reads the title, the kind of the document and its number.

The kind decides what the document is worth: a proforma is no invoice. So only a known wording of the title says it, and
nothing else ever does.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.codes import CODE, fits
from deterministic_parser.schemas.invoice.billingo.titles import CONTRADICTION, read_number, read_title
from deterministic_parser.schemas.invoice.billingo.v0001 import labels

if TYPE_CHECKING:
    from collections.abc import Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.billingo.v0001.pages import Page

PROFORMA = "proforma"
KINDS: Mapping[Label, str] = MappingProxyType(
    {labels.INVOICE: "invoice", labels.PROFORMA: PROFORMA, labels.CORRECTION: "correction"}
)
NUMBER_WIDTH = 514
# The number of a proforma can have spaces around its slash.
SPACED_NUMBER = "[0-9A-Z]+(?:-[0-9A-Z]+)* / [0-9]{4,}"
DOCUMENT_NUMBER = f"{CODE}|{SPACED_NUMBER}"
# "ACME-2031-17" has a year, which no number of a proforma has.
YEAR_NUMBER = "(?:.*-)?20[0-9]{2}-[0-9]+"


def read_heading(document: Document, page: Page) -> tuple[str | None, str]:
    """Reads the title and the number, and returns the kind of the document, if the title says it, and the number."""
    kind = read_title(document, page.title, KINDS)
    number = read_number(document, page.number, DOCUMENT_NUMBER, NUMBER_WIDTH)
    return kind, number


def check_kind(document: Document, kind: str, number: str, total: Decimal) -> None:
    """Warns if another part does not fit the kind. It is no proof, so the kind stays as it is printed."""
    start = f'The title says that this is of the kind "{kind}", but'
    other_form = YEAR_NUMBER if kind == PROFORMA else SPACED_NUMBER
    if fits(other_form, number):
        document.warn(CONTRADICTION, f'{start} its number is "{number}".')
    if total < 0 and kind != KINDS[labels.CORRECTION]:
        document.warn(CONTRADICTION, f"{start} its total is {total}.")
