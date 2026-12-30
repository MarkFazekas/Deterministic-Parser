"""Reads the pages behind the first one: all services, the settlement and the VAT summary."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.frame import OTHER_FOOT
from deterministic_parser.schemas.invoice.yettel.v0001.mistakes import (
    check_balance,
    check_bill,
    check_phone,
    check_rates,
)
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    HEADING,
    LEFT,
    SMALL,
    TABLE,
    are_even,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.yettel.v0001.rates import read_rates
from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows
from deterministic_parser.schemas.invoice.yettel.v0001.services import is_heading, read_phones, take_heading
from deterministic_parser.schemas.invoice.yettel.v0001.settlement import read_payments_until, read_settlement
from deterministic_parser.schemas.invoice.yettel.v0001.summary import read_summary

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.records import Bill, Phone

BELOW_HEAD = 166


def list_headings(pages: Sequence[Text]) -> Iterator[Text]:
    """Lists the headings without a number, which tell the language."""
    for page in pages:
        for line in _get_body(page).lines:
            if starts_at(line, HEADING) and not line.search("[0-9]"):
                yield line


def read_appendix(claims: Claims, bill: Bill) -> None:
    """Reads all tables in their order, over all pages."""
    document = claims.document
    rows = Rows(claims, map(_get_body, document.pages[1:]))
    _claim_block(rows, "appendix_note", LEFT)
    take_heading(rows, labels.FEES)
    take_heading(rows, labels.SIM_FEES)
    phones = _read_services(rows)
    check_bill(document, bill, phones)
    _read_closing(rows, bill, phones)
    rows.finish()


def _read_closing(rows: Rows, bill: Bill, phones: Sequence[Phone]) -> None:
    """Reads the settlement and the VAT summary. The first one is always there, so a lost end is never silent."""
    document = rows.claims.document
    _claim_block(rows, "notice", TABLE)
    take_heading(rows, labels.SETTLEMENT)
    balance = read_settlement(rows)
    check_balance(document, balance, bill)
    read_payments_until(rows, balance)
    # Without fees there is no VAT either.
    if phones:
        take_heading(rows, labels.VAT_SUMMARY)
        check_rates(document, read_rates(rows, bill), phones)


def _get_body(page: Text) -> Text:
    return page.within(top=BELOW_HEAD, bottom=OTHER_FOOT[0])


def _read_services(rows: Rows) -> Sequence[Phone]:
    """Reads the phone numbers and their summary, or the sentence that there are no fees."""
    line = rows.upcoming
    if line and starts_at(line, TABLE):
        rows.claims.require(rows.take(), labels.NO_FEES)
        return ()
    phones = read_phones(rows)
    for phone in phones:
        check_phone(rows.claims.document, phone)
    take_heading(rows, labels.SUMMARY)
    take_heading(rows, labels.SUMMARY_BY_SIM)
    read_summary(rows, phones)
    return phones


def _claim_block(rows: Rows, name: str, left: float) -> None:
    """Returns the lines above the next heading, which are no data. They are one text on one page."""
    lines: list[Text] = []
    while rows.upcoming and not is_heading(rows.upcoming):
        line = rows.take()
        lines.append(line)
        is_one_text = line.page == lines[0].page and are_even(lines)
        is_in_place = is_text(line, SMALL) and starts_at(line, left)
        if not is_one_text or not is_in_place:
            raise unexpected(line)
    if lines:
        rows.claims.texts.leave_as_text(name, *lines)
