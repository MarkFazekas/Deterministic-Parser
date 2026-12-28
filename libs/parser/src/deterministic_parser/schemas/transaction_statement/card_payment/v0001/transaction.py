"""Reads the table with the transaction: a header, and one row whose description has small lines below it."""

import re
from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.currencies import CODES, THREE_DECIMALS
from deterministic_parser.schemas.money import parse_money
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.dates import parse_date
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import (
    DATE,
    DESCRIPTION,
    DESCRIPTION_END,
    LINE_DISTANCE,
    MARGIN,
    claim_label,
    is_near,
    is_wrapped,
    take_run,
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
# The first six and the last four digits of a card with stars between them, or all of its 12 to 19 digits.
CARD_DIGITS = r"[0-9]{6}\*{2,9}[0-9]{4}|[0-9]{12,19}"
# The digits may stand in groups.
GROUP_GAP = r"(?<=[0-9*])[ -](?=[0-9*])"
# The decimals and the currency code at the end of an amount.
USUAL_END = r"[.][0-9]{2}\s[A-Z]{3}$"
THREE_DECIMALS_END = r"[.][0-9]{3}\s[A-Z]{3}$"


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
    is_same_page = above.page == header.page
    if not is_same_page or not is_near(frame, above, header, HEADER_DISTANCE):
        return False
    is_heading = frame.is_large(above) and frame.is_in(above, MARGIN)
    return is_heading and claim_label(document, above, HEADING)


def read_transaction(document: Document, frame: Frame, table: Table, account_currency: str) -> None:
    """Reads the header and the row, which may continue on the next page below a repeated header."""
    lines = _drop_repeated_headers(document, table)
    day, description, amount = table.header.cells
    # Another wording, such as one for the day of the booking or for a payment that was received, would change the
    # meaning of the date or the amount. So only the known ones are accepted.
    if document.label(day, VALUE_DATE):
        days = frame.take(lines, DATE, DESCRIPTION)
        document.data.read("value_date", *_connect(frame, days), convert=parse_date)
    if document.label(amount, MONEY_OUT):
        amounts = frame.take_amounts(lines, DESCRIPTION_END)
        _read_amount(document, _connect(frame, amounts), account_currency)
    if claim_label(document, description, DESCRIPTION_LABEL):
        texts = frame.take(lines, DESCRIPTION, DESCRIPTION_END)
        _read_description(document, frame, table.header, texts)


def _connect(frame: Frame, lines: Sequence[Text]) -> list[Text]:
    return frame.flow.take_connected(lines, LINE_DISTANCE * frame.unit)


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
    """Understands an amount before a currency code, with as many decimals as the layout prints: two or three."""
    text = "\n".join(line.text for line in lines)
    money = parse_money(text)
    if money is None or money.symbol not in CODES:
        return None
    end = THREE_DECIMALS_END if money.symbol in THREE_DECIMALS else USUAL_END
    return money if re.search(end, text) else None


def _read_description(document: Document, frame: Frame, header: Text, lines: Sequence[Text]) -> None:
    """Reads the description, whose lines have the usual size, and the small lines below it."""
    if not _is_below_header(document, frame, header, lines):
        return
    description: list[Text] = []
    details: list[Text] = []
    for line in take_run(frame, lines):
        # Nothing of the usual size follows the small lines.
        is_small = frame.is_small(line)
        is_expected = is_small or (frame.is_usual(line) and not details)
        if not is_expected:
            break
        block = details if is_small else description
        block.append(line)
    document.data.read("description", *description)
    _read_details(document, _group(document, frame, details))


def _is_below_header(document: Document, frame: Frame, header: Text, lines: Sequence[Text]) -> bool:
    """Tells whether the row starts where it must. If it does not fit below the header, all of it moves to a new page."""
    if not lines:
        return False
    number = lines[0].page
    same_page = [line for line in lines if line.page == number]
    row = document.pages[number - 1].pick(same_page)
    return is_near(frame, header, row, ROW_DISTANCE)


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


def _group(document: Document, frame: Frame, lines: Sequence[Text]) -> list[Detail]:
    """Puts each label together with its text. A line that neither has a label nor continues one is left out."""
    details: list[Detail] = []
    before: Text | None = None
    end = frame.place(DESCRIPTION_END)
    for line in lines:
        detail = _find_label(document, line)
        if detail:
            details.append(detail)
        elif before and _continues(frame, before, line, end):
            details[-1].lines.append(line)
        else:
            before = None
            continue
        before = line
    return details


def _continues(frame: Frame, before: Text, line: Text, end: float) -> bool:
    if line.search(SOME_LABEL) or _has_label(line):
        return False
    return is_wrapped(frame, before, line, end)


def _has_label(text: Text) -> bool:
    find = partial(text.find_words, any_case=True)
    return any(map(find, DETAILS.values()))


def _find_label(document: Document, line: Text) -> Detail | None:
    """Finds the label with which a line starts."""
    found = document.split_label(line, *DETAILS.values())
    if found is None or found.rest is None:
        return None
    for name, label in DETAILS.items():
        if label is found.label:
            return Detail(name, found.wording, [found.rest])
    return None


def _parse_card(text: str) -> str | None:
    """Returns the number as it is printed, if it can be one."""
    digits = re.sub(GROUP_GAP, "", text)
    return text if re.fullmatch(CARD_DIGITS, digits) else None
