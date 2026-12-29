"""Reads the title and the footer of the first page, which both have the name of the seller."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import CLEAR_LABELS, TITLE, TITLE_WITH_SELLER
from deterministic_parser.schemas.invoice.linkedin.v0001.vat_numbers import read_vat_number
from deterministic_parser.schemas.invoice.linkedin.v0001.wrapping import is_wrapped

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.sheets import Sheet

    Lines = Sequence[Text]

# The right edges of the text.
RIGHT = 592.5
VAT_RIGHT = 503


def read_seller(document: Document, sheet: Sheet) -> None:
    """Reads the title, the name and the footer. Without a seller, the title is only "Tax Invoice"."""
    first, *others = sheet.title
    found = document.split_label(first, TITLE, TITLE_WITH_SELLER)
    if found is None or found.rest is None:
        return
    name = [line for line in (found.rest, *others) if line]
    if found.label is TITLE:
        if not name:
            document.label(found.wording, TITLE)
        return
    is_seller = bool(name) and is_wrapped(sheet.title, RIGHT)
    if is_seller and _read_address(document, sheet, name):
        document.label(found.wording, TITLE_WITH_SELLER)
        read_vat_number(document, "seller_vat_number", sheet.vat, VAT_RIGHT)


def _read_address(document: Document, sheet: Sheet, name: Lines) -> bool:
    """Reads the name and the address, if the footer starts with the name in the title."""
    footer = document.pages[0].pick(sheet.address)
    wording = " ".join(line.text for line in name)
    repeated = footer.find_words(f"{wording},")
    # The first place with the name can be in the address behind another name.
    if repeated is None or footer.indexes.index(repeated.indexes[0]):
        return False
    address = footer.leave_out(repeated).lines
    if not address or not is_wrapped(sheet.address, RIGHT):
        return False
    # It reads all lines or none, so one of the two can be left over.
    for field, lines in (("seller_address", address), ("seller_name", name)):
        if not read_free_text(document, field, lines, clear=CLEAR_LABELS):
            return False
    return document.fixed_text(footer, f"{wording},")
