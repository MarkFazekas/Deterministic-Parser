"""Reads what is above the transaction: title, date, bank, holder and account."""

from itertools import takewhile
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.spacing import drop_crowded
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.dates import DATE_AT_THE_END, parse_date
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import (
    ACCOUNT_LABEL,
    ACCOUNT_VALUE,
    MARGIN,
    WORD_GAP,
    claim_label,
    is_near,
    is_wrapped,
    take_run,
)
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.transaction import read_title

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.transaction_statement.card_payment.v0001.check import Heading
    from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import Frame

TITLE = Label("title", "Statement")
ISSUE_DATE = Label("issue date", "Generated on")
IBAN = "iban"
# A row disappears when it is empty, so its place does not say which one it is.
ACCOUNT_LABELS: Mapping[str, Label] = MappingProxyType(
    {
        IBAN: Label("IBAN", "IBAN"),
        "bic": Label("BIC", "BIC"),
        "account_number": Label("account number", "Account Number"),
    }
)
TOP_LABELS = (TITLE, ISSUE_DATE, *ACCOUNT_LABELS.values())
# From the top of the last line of the name to that of the address, in units of the font size of the name.
ADDRESS_DISTANCE = 2.8
# The space above the holder, in units of the usual font size.
HOLDER_DISTANCE = 5.5


class Row(NamedTuple):
    """A row with a number of the account: its label and its lines."""

    label: Text
    lines: list[Text]


def read_heading(document: Document, heading: Heading) -> None:
    """Reads the title, which has the currency, and the date below it."""
    title, currency, subtitle = heading
    before = title.within(right=currency.left)
    after = title.within(left=currency.right)
    if claim_label(document, before or after, TITLE):
        document.data.read("currency", currency)
    day = subtitle.search(DATE_AT_THE_END)
    if day is None:
        return
    label = subtitle.within(right=day.left)
    if claim_label(document, label, ISSUE_DATE):
        document.data.read("issue_date", day, convert=parse_date)


def read_top(document: Document, frame: Frame, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads everything above the header of the table, which is the last of the lines."""
    *top, header = lines
    left = frame.take(top, MARGIN, ACCOUNT_LABEL)
    if left and read_title(document, frame, header, left[-1]):
        left.pop()
    _read_parties(document, frame, heading, left)
    _read_account(document, frame, top)


def _read_parties(document: Document, frame: Frame, heading: Heading, left: Sequence[Text]) -> None:
    """Reads the bank, which stands beside the title, and the holder of the account below it.

    A sample has the labels of the layout in all of these texts, also at the start of a line. So a known label makes
    none of them a leftover, as `read_free_text` would do.
    """
    end = heading.subtitle.bottom
    left = [line for line in left if not _is_over_title(line, heading)]
    if left and _is_beside(left[0], heading):
        # A long name of the bank may reach below the date.
        bank = _take_name(frame, left)
        document.data.read("bank_name", *bank)
        warn_about_labels(document, bank)
        bottoms = [line.bottom for line in bank]
        end = max((end, *bottoms))
        # Any other text beside the title is unexpected.
        below = left[len(bank) :]
        left = [line for line in below if not _is_beside(line, heading)]
    end += HOLDER_DISTANCE * frame.unit
    if left and _is_above(left[0], heading, end):
        _read_holder(document, frame, left)


def _read_account(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    """Reads the numbers of the account, which have their labels beside them."""
    left = frame.place(ACCOUNT_LABEL)
    parts = [line.take_column(left=left, right=frame.right) for line in lines]
    column = drop_crowded(list(filter(None, parts)))
    waiting = dict(ACCOUNT_LABELS)
    for row in _find_rows(frame, column):
        name = _find_name(row.label)
        # The same label again stays a leftover.
        label = waiting.pop(name, None) if name else None
        if name is None or label is None:
            continue
        document.label(row.label, label)
        document.data.read(name, *row.lines)
        if name == IBAN:
            _check_iban(document, row.lines)


def _find_name(label: Text) -> str | None:
    """Returns the field to which a label belongs, if its wording is known."""
    wording = label.text
    for name, known in ACCOUNT_LABELS.items():
        if known.is_known(wording):
            return name
    return None


def _check_iban(document: Document, lines: Sequence[Text]) -> None:
    printed = "".join(line.text for line in lines)
    if printed and not is_valid_iban(printed):
        message = "The IBAN is not valid: its check digits or its form are wrong. It is returned as it is printed."
        document.warn("invalid_iban", message, lines[0].page)


def _find_rows(frame: Frame, lines: Sequence[Text]) -> list[Row]:
    """Finds the labels, and beside each of them a text that may continue below."""
    rows: list[Row] = []
    # The text that the next line may continue.
    before: Text | None = None
    for line in lines:
        label, text = frame.split(line, frame.place(ACCOUNT_VALUE))
        if _is_row(frame, label, text):
            rows.append(Row(label, [text]))
        elif not label and before and _continues(frame, before, text):
            rows[-1].lines.append(text)
        else:
            text = line.pick(())
        before = text or None
    return rows


def _is_row(frame: Frame, label: Text, text: Text) -> bool:
    """Tells whether both parts start where they must and do not touch."""
    if not label or not frame.is_in(label, ACCOUNT_LABEL):
        return False
    if not text:
        return True
    is_apart = text.left - label.right >= WORD_GAP * frame.unit
    return is_apart and _is_value(frame, text)


def _continues(frame: Frame, before: Text, text: Text) -> bool:
    return _is_value(frame, text) and is_wrapped(frame, before, text, frame.right)


def _is_value(frame: Frame, text: Text) -> bool:
    """Tells whether a text is a single one at its place; two texts side by side are no value."""
    return text.is_single and frame.is_in(text, ACCOUNT_VALUE)


def _read_holder(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    """Reads the name, which is printed larger, and the address below it. Both may be missing."""
    name = _take_name(frame, lines)
    document.data.read("account_holder", *name)
    below = lines[len(name) :]
    usual = list(takewhile(frame.is_usual, below))
    if name and usual:
        above, first = name[-1], usual[0]
        if not is_near(frame, above, first, ADDRESS_DISTANCE):
            return
    address = take_run(frame, usual)
    document.data.read("account_holder_address", *address)
    warn_about_labels(document, (*name, *address))


def _take_name(frame: Frame, lines: Sequence[Text]) -> list[Text]:
    large = takewhile(frame.is_large, lines)
    return take_run(frame, list(large))


def _is_over_title(line: Text, heading: Heading) -> bool:
    title = heading.title
    return line.page == title.page and line.bottom <= title.top


def _is_beside(line: Text, heading: Heading) -> bool:
    return _is_above(line, heading, heading.subtitle.bottom)


def _is_above(line: Text, heading: Heading, end: float) -> bool:
    """Tells whether a line starts above an edge on the page of the title."""
    return line.page == heading.title.page and line.top <= end
