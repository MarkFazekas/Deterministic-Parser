"""Reads the table with the transaction: a header, and one row whose description has small lines below it."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.currencies import CODES
from deterministic_parser.schemas.money import parse_money
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.dates import parse_date
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import (
    DATE,
    DESCRIPTION,
    DESCRIPTION_END,
    LINE_DISTANCE,
    MARGIN,
    is_near,
    is_wrapped,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.money import Money
    from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import Frame

HEADING = Label("transaction", "Transaction")
VALUE_DATE = Label("value date", "Value date")
DESCRIPTION_LABEL = Label("description", "Description")
MONEY_OUT = Label("money out", "Money out")
CARD_NUMBER = "card_number"
# In the order in which they are printed. A line disappears when it is empty.
DETAILS: Mapping[str, Label] = MappingProxyType(
    {
        "paid_to": Label("paid to", "To:"),
        CARD_NUMBER: Label("card number", "Card:"),
        "authorization_code": Label("authorization code", "Authorization code:"),
    }
)
TABLE_LABELS = (HEADING, VALUE_DATE, DESCRIPTION_LABEL, MONEY_OUT, *DETAILS.values())
COLUMN_COUNT = 3
# In units of the larger font size, from the top of one line to the top of the next.
HEADER_DISTANCE = 3.1
ROW_DISTANCE = 3.2
# A line that starts like this has a label, also if nobody knows it.
SOME_LABEL = r"^[^:]{1,40}:(?=\s|$)"
# The digits of a card, of which some may be masked.
CARD_DIGITS = "[0-9*\u2022xX][0-9*\u2022xX. -]{6,}"


class Table(NamedTuple):
    """The header of the table, and the lines below it that start in one of its columns."""

    header: Text
    lines: Sequence[Text]


class Detail(NamedTuple):
    """A small line with a known label, and the lines that continue it."""

    name: str
    label: Text
    lines: list[Text]


def find_header(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the first line with three cells in the columns."""
    for index, line in enumerate(lines):
        if _is_header(frame, line.cells):
            return index
    message = "The header of the table is missing"
    raise SchemaError(message)


def is_in_table(frame: Frame, line: Text) -> bool:
    """Tells whether a line below the header starts in one of the columns."""
    if frame.is_in(line, DATE) or frame.is_in(line, DESCRIPTION):
        return True
    return line.left >= frame.place(DESCRIPTION_END)


def read_title(document: Document, frame: Frame, header: Text, above: Text) -> bool:
    """Reads the heading above the table, and tells whether it is there."""
    if above.page != header.page or not is_near(above, header, HEADER_DISTANCE):
        return False
    is_heading = frame.is_large(above) and frame.is_in(above, MARGIN)
    return is_heading and document.label_by_place(above, HEADING)


def read_transaction(document: Document, frame: Frame, table: Table, account_currency: str) -> None:
    """Reads the header and the row, which may continue on the next page below a repeated header."""
    lines = _drop_repeated_headers(document, table)
    day, description, amount = table.header.cells
    if document.label_by_place(day, VALUE_DATE):
        days = frame.take(lines, DATE, DESCRIPTION)
        document.data.read("value_date", *days, convert=parse_date)
    # Another wording, such as one for a payment that was received, would change the meaning of the amount.
    if document.label(amount, MONEY_OUT):
        amounts = frame.take(lines, DESCRIPTION_END)
        _read_amount(document, amounts, account_currency)
    if document.label_by_place(description, DESCRIPTION_LABEL):
        texts = frame.take(lines, DESCRIPTION, DESCRIPTION_END)
        _read_description(document, frame, table.header, texts)


def _is_header(frame: Frame, cells: Sequence[Text]) -> bool:
    if len(cells) != COLUMN_COUNT:
        return False
    day, description, amount = cells
    is_aligned = frame.is_in(day, DATE) and frame.is_in(description, DESCRIPTION)
    return is_aligned and frame.is_same(amount.right, frame.right)


def _drop_repeated_headers(document: Document, table: Table) -> list[Text]:
    """Claims the header where it is repeated at the top of a page."""
    wording = table.header.text
    page = table.header.page
    rest = []
    for line in table.lines:
        is_repeated = line.page != page and line.text == wording
        page = line.page
        if is_repeated:
            document.fixed_text(line, wording)
        else:
            rest.append(line)
    return rest


def _read_amount(document: Document, lines: Sequence[Text], account_currency: str) -> None:
    money = _parse_amount(lines)
    if money is None:
        return
    amount, currency = money
    document.data.read("money_out", *lines, convert=lambda _: amount)
    document.data.derive("money_out_currency", currency)
    if currency != account_currency:
        message = f"The amount is in {currency}, but the title says {account_currency}."
        document.warn("currencies_differ", message, lines[0].page)


def _parse_amount(lines: Sequence[Text]) -> Money | None:
    """Understands an amount with a currency code. The layout never prints a symbol instead."""
    money = parse_money("\n".join(line.text for line in lines))
    return money if money and money.symbol in CODES else None


def _read_description(document: Document, frame: Frame, header: Text, lines: Sequence[Text]) -> None:
    """Reads the description, whose lines have the usual size, and the small lines below it."""
    above, distance = header, ROW_DISTANCE
    description: list[Text] = []
    details: list[Text] = []
    for line in lines:
        # Nothing of the usual size follows the small lines.
        is_small = frame.is_small(line)
        is_expected = is_small or (frame.is_usual(line) and not details)
        if not is_expected or not is_near(above, line, distance):
            break
        block = details if is_small else description
        block.append(line)
        above, distance = line, LINE_DISTANCE
    document.data.read("description", *description)
    _read_details(document, _group(frame, details))


def _read_details(document: Document, details: Sequence[Detail]) -> None:
    order = tuple(DETAILS)
    places = [order.index(detail.name) for detail in details]
    # A text that wraps can start a line with the wording of a label. Then nobody can tell which one is the label.
    if places != sorted(set(places)):
        return
    for name, label, lines in details:
        document.label(label, DETAILS[name])
        convert = _parse_card if name == CARD_NUMBER else str
        document.data.read(name, *lines, convert=convert)


def _group(frame: Frame, lines: Sequence[Text]) -> list[Detail]:
    """Puts each label together with its text. A line that neither has a label nor continues one is left out."""
    details: list[Detail] = []
    before: Text | None = None
    end = frame.place(DESCRIPTION_END)
    for line in lines:
        detail = _find_label(line)
        if detail:
            details.append(detail)
        elif before and _continues(before, line, end):
            details[-1].lines.append(line)
        else:
            before = None
            continue
        before = line
    return details


def _continues(before: Text, line: Text, end: float) -> bool:
    return line.search(SOME_LABEL) is None and is_wrapped(before, line, end)


def _find_label(line: Text) -> Detail | None:
    """Finds the label with which a line starts."""
    for name, known in DETAILS.items():
        label = line.find_words(known)
        if label and label.left == line.left:
            rest = line.within(left=label.right)
            return Detail(name, label, [rest])
    return None


def _parse_card(text: str) -> str | None:
    """Returns the number as it is printed, if it can be one."""
    return text if re.fullmatch(CARD_DIGITS, text) else None
