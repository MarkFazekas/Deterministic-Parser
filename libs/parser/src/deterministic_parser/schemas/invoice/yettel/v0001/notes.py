"""Reads the small print of the first page, and what stands around the QR code."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    LEFT,
    SMALL,
    TINY,
    USUAL,
    are_even,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.yettel.v0001.values import parse_code
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

NOTES = (384, 512)
NOTES_RIGHT = 490
CAPTION = (368, 414.0)
CAPTION_LEFT = 494.6
MARK = (503, 524.0)
MARK_LEFT = 549.9
SIGNATURE = (515, 524.5)
TAX_FORM = "[0-9]{8}-[0-9]-[0-9]{2}"


def read_notes(claims: Claims) -> list[str]:
    """Reads the tax number of the customer and the notes below it, and returns what is missing."""
    page = claims.document.pages[0]
    top, bottom = NOTES
    text = page.within(top=top, bottom=bottom, right=NOTES_RIGHT)
    lines = text.lines
    are_small = all(_is_small(line) for line in lines)
    if not are_small or not are_even(lines):
        return []
    has_tax_number = bool(lines) and _read_tax_number(claims, lines[0])
    notes = lines[1:] if has_tax_number else lines
    if notes:
        _read_notes(claims, notes)
    return [] if has_tax_number else [labels.BUYER_TAX_NUMBER.role]


def read_surroundings(claims: Claims) -> None:
    """Claims the texts that are no data: the caption of the QR code, a mark and a sentence at the bottom."""
    page = claims.document.pages[0]
    top, bottom = CAPTION
    caption = page.within(left=CAPTION_LEFT - 1, top=top, bottom=bottom)
    if _is_block(caption.lines, CAPTION_LEFT, USUAL):
        claims.label(caption, labels.CODE_HINT)
    top, bottom = MARK
    mark = page.within(left=MARK_LEFT - 1, top=top, bottom=bottom)
    if _is_block(mark.lines, MARK_LEFT, TINY):
        claims.texts.leave_as_text("mark", *mark.lines)
    top, bottom = SIGNATURE
    signature = page.within(top=top, bottom=bottom, right=NOTES_RIGHT)
    if signature and _is_small(signature):
        claims.texts.leave_as_text("signature_note", signature)


def _is_small(line: Text) -> bool:
    return is_text(line, SMALL) and starts_at(line, LEFT)


def _is_block(lines: Sequence[Text], left: float, size: float) -> bool:
    are_texts = all(is_text(line, size) for line in lines)
    are_aligned = all(starts_at(line, left) for line in lines)
    return bool(lines) and are_texts and are_aligned and are_even(lines)


def _read_tax_number(claims: Claims, line: Text) -> bool:
    """Reads the first line if it has the tax number, and tells whether it has."""
    printed = line.search("^[^:]+:")
    # The original has a point behind the number, which ends a sentence.
    number = line.search(r"(?<=:\s)[^\s:]+?(?=[.]?$)")
    if printed is None or number is None:
        return False
    if parse_code(number.text) is None:
        return False
    if claims.label(printed, labels.BUYER_TAX_NUMBER):
        claims.document.data.read("buyer_tax_number", number)
        warn_about_form(claims.document, number, "a tax number", TAX_FORM)
        point = line.leave_out(printed).leave_out(number)
        if point:
            claims.repeat(point, ".")
    return True


def _check_direct_debit(claims: Claims, number: Text) -> None:
    """Warns if the ID for direct debit is not that of the customer, whose billing ID is a part of it."""
    billing_id = claims.billing_id
    if billing_id and billing_id not in number.text:
        message = f'The billing ID "{billing_id}" is not in the ID for direct debit "{number.text}".'
        claims.document.warn("contradictory_number", message, number)


def _read_notes(claims: Claims, notes: Sequence[Text]) -> None:
    """Reads the notes, the first of which can start with the ID for direct debit."""
    first, *others = notes
    fields = claims.document.data
    label = first.search("^[^:]+:")
    number = first.search(r"(?<=:\s)[0-9]+(?=[.]?(?:\s|$))")
    if label and labels.DIRECT_DEBIT.is_known(label.text):
        first = first.leave_out(label)
        if number:
            fields.derive("direct_debit_id", number.text)
            _check_direct_debit(claims, number)
    # A label can be the whole line.
    printed = filter(None, (first, *others))
    if claims.texts.is_prose(*printed):
        fields.read("notes", *notes)
