"""Reads the texts around the amounts: the title of the items, the remarks, the way of payment and the last lines."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import BARCODE, has_clear_label
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import BILLING, CLEAR_LABELS, STATUS
from deterministic_parser.schemas.invoice.dhl_duty.v0001.values import METHOD

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims, Titled

# It is in English in every document, so it does not tell the language.
ONLY_PAGE = "Page 1 of 1"


def read_closing(claims: Claims, billing: Titled | None) -> None:
    """Reads the titles of the tables and what stands below the public charges, but not the amounts."""
    sheet = claims.sheet
    # The number of the invoice stands behind this title.
    if billing is None or claims.label(billing.label, BILLING):
        claims.repeat(billing.rest if billing else None, "invoice_number")
    claims.label_at("breakdown")
    _read_remarks(claims)
    _read_method(claims)
    claims.repeat(sheet.find("invoice_barcode"), "invoice_number", BARCODE)
    note = sheet.find("closing_note")
    if note and not has_clear_label(note):
        claims.document.variable_text("closing_note", note)
        claims.warn_about_stamps([note])
    page_number = sheet.find("page_number")
    if page_number and claims.document.fixed_text(page_number, ONLY_PAGE):
        claims.found["page_number"] = ONLY_PAGE


def _read_remarks(claims: Claims) -> None:
    places = (claims.sheet.find("remark 0"), claims.sheet.find("remark 1"))
    lines = [line for line in places if line]
    is_known = claims.label_at("remarks")
    if is_known and lines and read_free_text(claims.document, "remarks", lines, clear=CLEAR_LABELS):
        claims.warn_about_stamps(lines)


def _read_method(claims: Claims) -> None:
    method = claims.sheet.find("payment_method")
    if not claims.label_at("payment_method") or method is None:
        return
    if METHOD.fullmatch(method.text):
        read_free_text(claims.document, "payment_method", [method], clear=CLEAR_LABELS)
        STATUS.warn_about_method(claims.document, method)
