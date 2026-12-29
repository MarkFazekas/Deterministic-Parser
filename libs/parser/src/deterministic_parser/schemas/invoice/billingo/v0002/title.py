"""Reads the title, the kind of the document and its number.

The kind decides what the document is worth: an advance invoice is settled by another one. So only a known wording of the
title says it, and nothing else ever does.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.codes import CODE
from deterministic_parser.schemas.invoice.billingo.titles import CONTRADICTION, read_number, read_title
from deterministic_parser.schemas.invoice.billingo.v0002 import labels

if TYPE_CHECKING:
    from collections.abc import Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.billingo.v0002.pages import Page

KINDS: Mapping[Label, str] = MappingProxyType({labels.INVOICE: "invoice", labels.ADVANCE_INVOICE: "advance invoice"})
NUMBER_WIDTH = 522.6
# Some sellers have spaces around the slash behind their prefix.
DOCUMENT_NUMBER = f"{CODE}|[0-9A-Z]+(?:-[0-9A-Z]+)* / [0-9]{{4}}-[0-9]+"


def read_heading(document: Document, page: Page) -> str | None:
    """Reads the title and the number, and returns the kind of the document if the title says it."""
    kind = read_title(document, page.title, KINDS)
    read_number(document, page.number, DOCUMENT_NUMBER, NUMBER_WIDTH)
    return kind


def check_total(document: Document, kind: str, total: Decimal) -> None:
    """Warns if the total does not fit the kind. It is no proof, so the kind stays as it is printed."""
    if total < 0:
        message = f'The title says that this is of the kind "{kind}", but its total is {total}.'
        document.warn(CONTRADICTION, message)
