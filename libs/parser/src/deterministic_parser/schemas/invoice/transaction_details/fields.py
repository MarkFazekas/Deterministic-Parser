"""Reads the fields at the top, except for the gross amount."""

import re
from functools import partial
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import MONTHS
from deterministic_parser.schemas.invoice.transaction_details import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.grid import are_at_place
from deterministic_parser.schemas.invoice.transaction_details.moment import read_moment

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.frame import Frame
    from deterministic_parser.schemas.invoice.transaction_details.grid import Field
    from deterministic_parser.schemas.invoice.transaction_details.parts import Sheet

MONTH_START = "|".join(month[:3] for month in MONTHS)
TRANSACTION_ID = re.compile("(?=.*[0-9])[0-9A-Z]{10,}")
# The usual form. Without its own label, an ID needs it to be a transaction ID, and with it, to be none of the seller.
USUAL_ID = re.compile("(?=.*[0-9])[0-9A-Z]{17}")
AGREEMENT_ID = re.compile("B-(?=.*[0-9])[0-9A-Z]{10,}")
# The seller chooses its form. A random one is long enough to be told from a word if it happens to have no digit.
INVOICE_ID = re.compile(r"(?=.*[0-9]|.{20})\S+")
# What no ID, type or status is: a date, an amount, and an email or web address.
OTHER_VALUES = (
    re.compile(r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"),
    re.compile(rf"[0-9]{{1,2}}([./-])(?i:{MONTH_START})[a-z]*\1[0-9]{{2,4}}"),
    re.compile(r"\W{0,3}[A-Z]{0,3}\W?[0-9]+(?:[.,][0-9]{3})*[.,][0-9]{2,3}[A-Z]{0,3}"),
    re.compile(r"(?i).*(?:@|://|\bwww[.]).*"),
)
WORDS = re.compile("[^0-9:$€£¥]+")
# The page says "Completed" for a payment that went through.
STATUS = re.compile(rf"Completed(?:{WORDS.pattern})?")


class _Usual(NamedTuple):
    """How a field with one value is read."""

    name: str
    # Tells whether a text has the form of the value.
    has_form: Callable[[str], bool]
    # A word can be broken at any letter where the column ends.
    is_word: bool


def read_fields(sheet: Sheet, fields: Sequence[Field]) -> None:
    """Reads the fields with one value and the date, if they are in their order."""
    ordered = order_fields(sheet.frame, fields)
    printed = [role for _, role in ordered]
    for field, role in ordered:
        if role == labels.DATE:
            read_moment(sheet, field)
        elif role in SINGLE_VALUES and _is_clear_id(field, role, printed):
            _read_value(sheet, field, role)


def order_fields(frame: Frame, fields: Sequence[Field]) -> list[tuple[Field, Label]]:
    """Returns the fields without the gross amount, each with the label that it should have.

    There are none if they are not in their order, because then nobody knows what the page is.
    """
    others = [field for field in fields if field.label != labels.GROSS]
    printed = [field.label for field in others]
    if _is_transaction_id_moved(printed):
        printed[printed.index(labels.INVOICE_ID)] = labels.TRANSACTION_ID
    places = list(map(frame.design.fields.labels.index, printed))
    if any(before >= after for before, after in pairwise(places)):
        return []
    return list(zip(others, printed, strict=True))


def _is_transaction_id_moved(printed: Sequence[Label]) -> bool:
    """Tells whether the label "Invoice ID" stands above the transaction ID.

    The page does so if the seller gave no invoice ID: the label "Transaction ID" is missing, and the other one stands
    at its place in front of the status. The invoice ID of a seller always stands behind the status.
    """
    has_both = {labels.INVOICE_ID, labels.STATUS} <= set(printed)
    if labels.TRANSACTION_ID in printed or not has_both:
        return False
    return printed.index(labels.INVOICE_ID) < printed.index(labels.STATUS)


def _is_clear_id(field: Field, role: Label, printed: Sequence[Label]) -> bool:
    """Tells whether an ID below the label "Invoice ID" is certainly that of the seller, or that of the transaction."""
    if field.label != labels.INVOICE_ID:
        return True
    is_usual = USUAL_ID.fullmatch(field.text) is not None
    if role == labels.TRANSACTION_ID:
        return is_usual
    return labels.TRANSACTION_ID in printed and not is_usual


def _warn_about_moved_id(document: Document, line: Text) -> None:
    message = (
        f'"{line.text}" is printed as the invoice ID, but it stands where the transaction ID is missing. It is '
        "returned as the transaction ID."
    )
    document.warn("transaction_id_as_invoice_id", message, line)


def _is_code(pattern: re.Pattern[str], text: str) -> bool:
    return pattern.fullmatch(text) is not None and not _is_other_value(text)


def _is_words(pattern: re.Pattern[str], text: str) -> bool:
    is_other = _is_other_value(text) or labels.tells_of_return(text)
    return pattern.fullmatch(text) is not None and not is_other


def _is_other_value(text: str) -> bool:
    return any(other.fullmatch(text) for other in OTHER_VALUES)


_is_status = partial(_is_words, STATUS)
STATUS_VALUE = _Usual("transaction_status", _is_status, is_word=False)
SINGLE_VALUES: Mapping[Label, _Usual] = MappingProxyType(
    {
        labels.TYPE: _Usual("transaction_type", partial(_is_words, WORDS), is_word=False),
        labels.TRANSACTION_ID: _Usual("transaction_id", partial(_is_code, TRANSACTION_ID), is_word=True),
        labels.STATUS: STATUS_VALUE,
        labels.INVOICE_ID: _Usual("invoice_number", partial(_is_code, INVOICE_ID), is_word=True),
        labels.AGREEMENT_ID: _Usual("billing_agreement_id", partial(_is_code, AGREEMENT_ID), is_word=True),
        labels.REASON: _Usual("reason", partial(_is_words, WORDS), is_word=False),
    },
)


def _read_value(sheet: Sheet, field: Field, role: Label) -> None:
    """Reads a field with one value. Its label can be another one than that of its role."""
    usual = SINGLE_VALUES[role]
    forms = sheet.frame.design.fields
    form = forms.status if role == labels.STATUS else forms.usual
    is_at_place = are_at_place(sheet.frame, field, form)
    if not is_at_place or not usual.has_form(field.text):
        return
    are_full = blocks.are_broken if usual.is_word else blocks.are_full
    is_text = are_full(sheet.frame, field.lines, field.width)
    if not is_text or any(map(_has_any_label, field.lines)):
        return
    sheet.document.label(field.wording, field.label)
    sheet.document.data.read(usual.name, *field.lines)
    if field.label != role:
        _warn_about_moved_id(sheet.document, field.lines[0])


def _has_any_label(line: Text) -> bool:
    """Tells whether a value has a label anywhere, so that nobody knows where it ends, or is the header of a column."""
    if any(label.is_known(line.text) for label in labels.TABLE_LABELS):
        return True
    known = (*labels.CLEAR_LABELS, *labels.USUAL_LABELS)
    return any(line.find_words(label, any_case=True) for label in known)
