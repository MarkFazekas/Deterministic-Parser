"""Reads the title, and what every page repeats: the number of the invoice, the corner and the footer."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.postal_services.v0001.claims import has_clear_label
from deterministic_parser.schemas.invoice.postal_services.v0001.labels import INVOICE, INVOICE_NUMBER, ORIGINAL, PAGE
from deterministic_parser.schemas.invoice.postal_services.v0001.pages import join_lines
from deterministic_parser.schemas.invoice.postal_services.v0001.values import parse_document_number
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.postal_services.v0001.pages import Frame

NUMBER_OF_PAGE = "[1-9][0-9]*/[1-9][0-9]*$"


def list_top_labels(frames: Sequence[Frame]) -> Sequence[Text]:
    """Lists the texts of this part that may be labels."""
    first = frames[0]
    corner = [first.mark, first.page_number]
    return [text for text in (first.title, first.number_label, *corner) if text]


def read_top(claims: Claims, frames: Sequence[Frame]) -> None:
    """Reads the title and the number, and compares all pages with the first one."""
    first = frames[0]
    _read_title(claims, first.title)
    if first.number and claims.label(first.number_label, INVOICE_NUMBER):
        claims.read("invoice_number", first.number, convert=parse_document_number)
    if first.number and "invoice_number" in claims.found:
        warn_about_form(claims.document, first.number, "an invoice number")
    for number, frame in enumerate(frames, start=1):
        claims.label(frame.mark, ORIGINAL)
        _check_page_number(claims, frame.page_number, f"{number}/{len(frames)}")
    for frame in frames[1:]:
        _repeat_number(claims, frame)
    _read_footers(claims, frames)


def _read_title(claims: Claims, title: Text | None) -> None:
    if title is None or title.search("[0-9:]"):
        return
    if INVOICE.is_known(title.text):
        claims.read("title", title)
        claims.document.data.derive("kind", "invoice")
    elif claims.is_foreign:
        claims.read("title", title)
        message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or something else.'
        claims.document.warn("unknown_kind", message, title)


def _check_page_number(claims: Claims, printed: Text | None, expected: str) -> None:
    """Claims a line such as "Page 1/2" if it is right. If a page is lost or at another place, it stays a leftover."""
    number = printed.search(NUMBER_OF_PAGE) if printed else None
    if printed is None or number is None:
        claims.document.warn("part_missing", f"Page {expected} does not say which page it is.")
        return
    if number.text != expected:
        message = f'This is page {expected}, but it says "{printed.text}", so a page is missing or at another place.'
        claims.document.warn("part_missing", message, printed)
        return
    if claims.label(printed.leave_out(number), PAGE):
        claims.document.fixed_text(number, number.text)


def _repeat_number(claims: Claims, frame: Frame) -> None:
    is_empty = frame.number_label is None and frame.number is None
    if is_empty and "invoice_number" not in claims.found:
        return
    if claims.repeat(frame.number, "invoice_number"):
        claims.label(frame.number_label, INVOICE_NUMBER)
    else:
        message = f"Page {frame.page.page} does not have the invoice number of the first page."
        claims.document.warn("part_missing", message)


def _read_footers(claims: Claims, frames: Sequence[Frame]) -> None:
    """Returns the footer once. One that is not the same as on the first page stays a leftover."""
    first = frames[0].footer
    if any(map(has_clear_label, first)):
        return
    claims.document.variable_text("footer", *first)
    claims.warn_about_stamps(first)
    for frame in frames[1:]:
        if join_lines(frame.footer) == join_lines(first):
            for line in frame.footer:
                claims.document.fixed_text(line, line.text)
