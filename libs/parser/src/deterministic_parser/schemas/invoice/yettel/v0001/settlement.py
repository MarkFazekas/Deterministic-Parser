"""Reads the balance before and after the invoice, and the payments since the previous one."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.places import SMALL, TABLE, is_text, make_columns, starts_at
from deterministic_parser.schemas.invoice.yettel.v0001.records import Balance
from deterministic_parser.schemas.invoice.yettel.v0001.rows import make_header, missing
from deterministic_parser.schemas.invoice.yettel.v0001.values import (
    SHORT_DATE,
    USUAL_CODE,
    parse_amount,
    parse_code,
    parse_date,
    parse_short_date,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from datetime import date

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows

TEXT_END = 400
HEADER = make_header(
    1,
    {TEXT_END: labels.DESCRIPTION, 500: labels.SETTLEMENT_DATE},
    {600: labels.TOTAL},
)
COLUMNS = make_columns(
    {"text": (TEXT_END, TABLE), "date": (500, 411)},
    {"amount": (600, 570)},
)


class Row(NamedTuple):
    """A row of the table. All but one of its parts can be missing."""

    text: Text
    date: Text
    amount: Text


def read_settlement(rows: Rows) -> Balance:
    """Reads the table and the sentence below it."""
    rows.take_header(HEADER)
    page = rows.page
    row = _take(rows)
    previous = Decimal(0)
    # The first bill of a customer has no previous balance.
    if row.amount:
        previous = _read_previous(rows, row)
        row = _take(rows)
    if row.date or row.amount:
        raise missing(row)
    rows.claims.require(row.text, labels.SETTLEMENTS)
    payments, row = _read_payments(rows)
    remaining = _read_balance(rows, row, labels.REMAINING_BALANCE, "remaining_balance")
    current = _read_balance(rows, _take(rows), labels.CURRENT_BALANCE, "current_balance")
    closing = _read_balance(rows, _take(rows), labels.CLOSING_BALANCE, "closing_balance")
    return Balance(previous, payments, remaining, current, closing, page)


def read_payments_until(rows: Rows, balance: Balance) -> None:
    """Reads the sentence with the day until which payments count. Without payments it can be missing."""
    line = rows.upcoming
    if line is None or not _is_sentence(line):
        if balance.payments:
            message = "There are payments, but not the sentence with the day until which they count."
            rows.claims.document.warn("part_missing", message, balance.page)
        return
    rows.take()
    day = line.search(SHORT_DATE)
    if day is None:
        raise unexpected(line)
    rows.claims.require(line.leave_out(day), labels.PAYMENTS_UNTIL)
    rows.claims.document.data.read("payments_until", day, convert=parse_short_date)


def _is_sentence(line: Text) -> bool:
    return is_text(line, SMALL) and starts_at(line, TABLE)


def _take(rows: Rows) -> Row:
    return Row(**rows.take_cells(COLUMNS, HEADER))


def _read_previous(rows: Rows, row: Row) -> Decimal:
    """Reads the balance of the invoice before. Some documents leave out its label, but no other row has this place."""
    fields = rows.claims.document.data
    printed = row.text
    if printed:
        number = printed.search(r"(?<=:\s)\S+(?=\s?[)]$)")
        if number is None or parse_code(number.text) is None:
            raise unexpected(printed)
        rows.claims.require(printed.leave_out(number), labels.PREVIOUS_BALANCE)
        fields.read("previous_invoice_number", number)
        warn_about_form(rows.claims.document, number, "the number of an invoice", USUAL_CODE)
    # This one can be later than the invoice.
    fields.read("previous_balance_date", row.date, convert=parse_date)
    amount = fields.read("previous_balance", row.amount, convert=parse_amount)
    if amount is None or not row.date:
        raise missing(row)
    return amount


def _read_payments(rows: Rows) -> tuple[list[Decimal], Row]:
    """Reads the payments, and returns the first row without a date too, which is the balance after them."""
    payments = []
    row = _take(rows)
    while row.date:
        if not row.text:
            raise missing(row)
        payment = rows.claims.document.data.add_row("payments")
        rows.claims.texts.free(payment, "description", row.text)
        day = payment.read("payment_date", row.date, convert=parse_date)
        _check_day(rows.claims, day, row.date)
        amount = payment.read("amount", row.amount, convert=parse_amount)
        if amount is None:
            raise missing(row)
        payments.append(amount)
        row = _take(rows)
    return payments, row


def _check_day(claims: Claims, day: date | None, text: Text) -> None:
    """Warns about a payment after the invoice, which cannot know it."""
    if day and claims.issue_date and day > claims.issue_date:
        message = f"There is a payment on {text.text}, which is later than the date of the invoice."
        claims.document.warn("contradictory_dates", message, text)


def _read_balance(rows: Rows, row: Row, label: Label, name: str) -> Decimal:
    rows.claims.require(row.text, label)
    amount = rows.claims.document.data.read(name, row.amount, convert=parse_amount)
    if amount is None or row.date:
        raise missing(row)
    return amount
