"""Reads the title of the first page and the line below it, and claims the title of the others."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.claims import split_pair
from deterministic_parser.schemas.invoice.yettel.v0001.frame import find_title
from deterministic_parser.schemas.invoice.yettel.v0001.places import USUAL, is_text, starts_at

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

COPY_LEFT = 192.9
COPY = (39, 53)
RIGHT = 360


def read_title(claims: Claims) -> None:
    """Reads the title, and the kind only if both of its wordings are known."""
    page = claims.document.pages[0]
    fields = claims.document.data
    title = find_title(page)
    if title is None:
        return
    halves = split_pair(title, labels.TITLE)
    known = labels.TITLE.first
    is_invoice = halves is not None and known.is_known(halves.first.text)
    fields.read("title", title)
    if is_invoice:
        fields.derive("kind", "invoice")
    else:
        message = f'"{title.text}" is not a known title, so the kind of the document is not certain.'
        claims.document.warn("unknown_kind", message, title)


def read_copy_note(claims: Claims) -> None:
    """Reads the line that tells which copy this is, such as "Original invoice, copy 1 (1/1)"."""
    top, bottom = COPY
    first = claims.document.pages[0]
    row = first.within(top=top, bottom=bottom)
    note = row.within(left=COPY_LEFT - 1, right=RIGHT)
    if not is_text(note, USUAL) or not starts_at(note, COPY_LEFT):
        return
    # Whatever the words are, the numbers of the copy and of the parts are always there.
    if note.search(r"[0-9].*[(][0-9]+/[0-9]+[)]$") is None:
        return
    is_known = labels.COPY_NOTE.is_known(_leave_out_numbers(note).text)
    if not is_known and not claims.is_foreign:
        return
    claims.document.data.read("copy_note", note)
    if not is_known:
        message = f'"{note.text}" is not a known note about the copy, which may say more about the document.'
        claims.document.warn("unknown_message", message, note)


def claim_appendix_title(claims: Claims, page: Text) -> None:
    """Claims the title of another page."""
    title = find_title(page)
    if title is None or not claims.pair(title, labels.APPENDIX):
        message = f"Page {page.page} does not have the title of an appendix"
        raise SchemaError(message)


def _leave_out_numbers(note: Text) -> Text:
    """Leaves out the numbers of the copy and of the parts of the invoice."""
    while number := note.search("[0-9/]+"):
        note = note.leave_out(number)
    return note
