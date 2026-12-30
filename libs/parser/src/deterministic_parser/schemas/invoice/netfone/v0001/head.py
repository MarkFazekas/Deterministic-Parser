"""Reads what stands at the top of the pages: the title, the customer number, the page number and the table header."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.netfone.v0001.check import PAGE_NUMBER
from deterministic_parser.schemas.invoice.netfone.v0001.claims import resembles_label
from deterministic_parser.schemas.invoice.netfone.v0001.labels import COPY, CUSTOMER_NUMBER, INVOICE
from deterministic_parser.schemas.invoice.netfone.v0001.parties import split_field

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.netfone.v0001.sheet import Sheet


def list_head_labels(sheets: Sequence[Sheet]) -> Iterator[Text]:
    """Lists the texts at the top of the pages that may be labels."""
    for sheet in sheets:
        yield from filter(None, (sheet.title, sheet.customer, _find_words(sheet)))


def read_title(document: Document, title: Text | None) -> None:
    """Reads the title as it is printed. Only a known one tells what the document is."""
    if title is None or title.search("[0-9:]"):
        return
    is_known = INVOICE.is_known(title.text)
    if resembles_label(title) and not is_known:
        return
    document.data.read("title", title)
    if is_known:
        document.data.derive("kind", "invoice")
        return
    message = f'"{title.text}" is not a known title, so `kind` is empty. The document may not be an invoice.'
    document.warn("unknown_kind", message, title)


def read_heads(claims: Claims, sheets: Sequence[Sheet], customer: Text | None) -> None:
    """Compares the top of each page with the document. What does not agree stays a leftover."""
    page_count = len(claims.document.pages)
    are_right = [sheet.has_right_number and sheet.page_count == page_count for sheet in sheets]
    is_whole = all(are_right) and len(sheets) == page_count
    if not is_whole:
        numbers = ", ".join(sheet.printed_number for sheet in sheets)
        message = (
            f"Pages are missing, doubled or not in their order. The file has {page_count}, with the numbers {numbers}."
        )
        claims.document.warn("pages_doubtful", message)
    for sheet in sheets:
        if claims.label(_find_words(sheet), COPY) and is_whole:
            number = sheet.copy.search(PAGE_NUMBER) or sheet.copy
            claims.document.fixed_text(number, number.text)
        _claim_customer(claims, sheet.customer, customer)


def _claim_customer(claims: Claims, printed: Text | None, customer: Text | None) -> None:
    """Claims the customer number at the top of a page if it is the one that is read."""
    field = split_field(printed) if printed else None
    if field is None or customer is None:
        return
    is_same = field.rest.text == customer.text
    if is_same and claims.label(field.label, CUSTOMER_NUMBER):
        claims.document.fixed_text(field.rest, field.rest.text)


def claim_repeated_headers(claims: Claims, sheets: Sequence[Sheet]) -> None:
    """Claims the header of the table on each further page, if it is the same as the first one."""
    first, *others = [sheet.header.cells for sheet in sheets if sheet.header]
    for cells in others:
        for original, repeated in zip(first, cells, strict=True):
            if repeated.text == original.text:
                claims.document.fixed_text(repeated, repeated.text)


def _find_words(sheet: Sheet) -> Text:
    """Finds the words around the page number, such as "Original copy, page"."""
    number = sheet.copy.search(PAGE_NUMBER)
    return sheet.copy.leave_out(number) if number else sheet.copy
