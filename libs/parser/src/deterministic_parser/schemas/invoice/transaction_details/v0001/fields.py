"""Reads the fields at the top, except for the gross amount."""

import re
from functools import partial
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.dates import parse_full_date, parse_time, parse_zone
from deterministic_parser.schemas.invoice.transaction_details.v0001.grid import STATUS_FORM, USUAL_FORM, are_at_place
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import join, read_typed_text, squash

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.v0001.grid import Field, Form
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Sheet

TRANSACTION_ID = re.compile("(?=.*[0-9])[0-9A-Z]{10,}")
# The usual form. Without its own label, an ID needs it to be a transaction ID, and with it, to be none of the seller.
USUAL_ID = re.compile("(?=.*[0-9])[0-9A-Z]{17}")
AGREEMENT_ID = re.compile("B-(?=.*[0-9])[0-9A-Z]{10,}")
# The seller chooses its form. A random one is long enough to be told from a word if it happens to have no digit.
INVOICE_ID = re.compile(r"(?=.*[0-9]|.{20})\S+")
DATE_FORM = re.compile(r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?")
WORDS = re.compile("[^0-9:]+")
# The page says "Completed" for a payment that went through.
STATUS = re.compile("Completed[^0-9:]*")
# The parts of a moment such as `09 March 2027 at 2:05:09 PM PST`.
DAY = "^[0-9]+ [A-Za-z]+ [0-9]+(?= at )"
LINK = "(?<=[0-9] )at(?= [0-9])"
CLOCK = r"(?<= at )[0-9:]+ [AP]M(?=\s|$)"


class _Usual(NamedTuple):
    """How a field with one value is read."""

    name: str
    # Tells whether a text has the form of the value.
    has_form: Callable[[str], bool]
    # A word can be broken at any letter where the column ends.
    is_word: bool
    form: Form = USUAL_FORM


class _Moment(NamedTuple):
    """The parts of a date with a time."""

    day: Text
    link: Text
    clock: Text
    # The time zone, if it stands on the same line.
    rest: Text


def read_fields(sheet: Sheet, fields: Sequence[Field], names: Sequence[str]) -> str:
    """Reads the fields, if they are in their order, and returns the note to the seller, who has these names."""
    others = [field for field in fields if field.label != labels.GROSS]
    printed = [field.label for field in others]
    is_moved = _is_transaction_id_moved(printed)
    if is_moved:
        printed[printed.index(labels.INVOICE_ID)] = labels.TRANSACTION_ID
    places = list(map(labels.FIELDS.index, printed))
    if any(before >= after for before, after in pairwise(places)):
        return ""
    note = ""
    for field, role in zip(others, printed, strict=True):
        if role == labels.DATE:
            _read_moment(sheet, field)
        elif role == labels.NOTE:
            note = _read_note(sheet, field, names)
        elif _is_clear_id(field, role, printed):
            _read_value(sheet, field, role)
    return note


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


def _read_moment(sheet: Sheet, field: Field) -> None:
    """Reads the date, the time and the time zone, which can stand on the next line."""
    is_text = blocks.are_full(sheet.frame, field.lines, field.width)
    if not is_text or not are_at_place(sheet.frame, field):
        return
    first, *others = field.lines
    moment = _split_moment(first)
    if moment is None:
        return
    zone = list(filter(None, (moment.rest, *others)))
    printed = "\n".join(text.text for text in zone)
    is_zone = parse_zone(printed) is not None
    is_day = parse_full_date(moment.day.text) is not None
    if not is_zone or not is_day or parse_time(moment.clock.text) is None:
        return
    fields = sheet.document.data
    sheet.document.label(field.wording, labels.DATE)
    sheet.document.fixed_text(moment.link, "at")
    fields.read("transaction_date", moment.day, convert=parse_full_date)
    fields.read("transaction_time", moment.clock, convert=parse_time)
    fields.read("time_zone", *zone)


def _split_moment(line: Text) -> _Moment | None:
    day, link, clock = map(line.search, (DAY, LINK, CLOCK))
    if not day or not link or not clock:
        return None
    rest = line.leave_out(day).leave_out(link)
    return _Moment(day, link, clock, rest.leave_out(clock))


def _read_note(sheet: Sheet, field: Field, names: Sequence[str]) -> str:
    """Reads the note to the seller, whose label ends with the name of the seller and can take several lines."""
    document = sheet.document
    label = field.wording.find_words(labels.NOTE)
    if label is None or not are_at_place(sheet.frame, field):
        return ""
    printed = [field.wording.leave_out(label), *field.lines]
    end = _find_end(printed, set(map(squash, names)))
    note = printed[end:]
    if not read_typed_text(document, "note", note):
        return ""
    document.label(label, labels.NOTE)
    for line in printed[:end]:
        document.fixed_text(line, line.text)
    return join(note)


def _find_end(lines: Lines, names: set[str]) -> int:
    """Counts the lines of the name in the label. The page does not show where it ends, so it has to be a known one."""
    name = ""
    for count, line in enumerate(lines, start=1):
        name += squash(line.text)
        if name in names:
            return count
    return len(lines)


def _is_code(pattern: re.Pattern[str], text: str) -> bool:
    is_date = DATE_FORM.fullmatch(text) is not None
    return pattern.fullmatch(text) is not None and not is_date


def _is_words(pattern: re.Pattern[str], text: str) -> bool:
    return pattern.fullmatch(text) is not None and not labels.tells_of_return(text)


_is_status = partial(_is_words, STATUS)
STATUS_VALUE = _Usual("transaction_status", _is_status, is_word=False, form=STATUS_FORM)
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
    is_at_place = are_at_place(sheet.frame, field, usual.form)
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
    """Tells whether a value has a label anywhere, so that nobody knows where it ends."""
    known = (*labels.CLEAR_LABELS, *labels.USUAL_LABELS)
    return any(line.find_words(label, any_case=True) for label in known)
