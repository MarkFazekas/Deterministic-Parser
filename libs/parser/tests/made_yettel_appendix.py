"""Draws the pages behind the first one of made phone bills with the layout Yettel."""

from itertools import groupby
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_yettel_amounts import NOTHING, ZERO, Amounts, add_up, list_rates, parse_number, plain
from made_yettel_pages import (
    CELL,
    CELL_LABEL,
    LARGE,
    LEFT,
    LINE,
    RIGHT_PART,
    ROW,
    TERM_LABEL,
    VALUE_LEFT,
    Pages,
    Style,
)

if TYPE_CHECKING:
    from decimal import Decimal

    from made_yettel_amounts import MadeGroup, MadeItem, MadePhone

HEAD_TOP = 117.1
HEADING = 28.5
TABLE = 39.6
SUBHEADING = Style(8, "Helvetica-Bold")
# The lowest top of a row.
END = 790
ITEM_RIGHTS = (261.8, 307, 393.2, 409.4, 462.9, 516.6, 569)
SUM_RIGHTS = (466.2, 515.4, 570)
SUMMARY_RIGHTS = (202.9, 269.9, 323.8, 373.1, 426.5, 507.9, 570)
RATE_RIGHTS = (424.5, 570)
NO_FEES = "There are no fees to invoice."
ITEMS = "items"
SUMS = "sums"
SUMMARY = "summary"
SETTLEMENT = "settlement"
RATES = "rates"
BOLD_LABELS = ("Financial settlements", "Remaining balance", "Closing balance")
DESCRIPTION = (TABLE, "Description")
AMOUNTS = ((435.1, "Net/amount @"), (486.4, "VAT/amount @"), (546.8, "Total @"))
# The left edge of each column and its label.
HEADERS = MappingProxyType(
    {
        ITEMS: (
            DESCRIPTION,
            (184.2, "Period"),
            (237.9, "Number/of calls/pcs"),
            (275.7, "Invoiced/quantity"),
            (319.2, "Invoiced/unit"),
            (361, "Net/unit price/@"),
            (398, "VAT/rate %"),
            *AMOUNTS,
        ),
        SUMS: (DESCRIPTION, *AMOUNTS),
        SUMMARY: (
            (TABLE, "Mobile number"),
            (159.6, "Telecom/services @"),
            (222.1, "Non-telecom/services @"),
            (292.3, "Net/amount @"),
            (342.6, "VAT/amount @"),
            (394, "Total @"),
            (443.7, "Items that change/the payment @"),
            (539, "To pay @"),
        ),
        SETTLEMENT: (DESCRIPTION, (411, "Date"), (546.8, "Total @")),
        RATES: ((TABLE, "Tax rate"), (386.2, "VAT base @"), (524, "VAT amount @")),
    }
)


def write_appendix(pages: Pages, payable: Amounts) -> None:
    """Draws all tables on as many pages as they need."""
    _write_head(pages)
    _write_services(pages)
    _write_settlement(pages, payable.gross)
    if pages.bill.phones:
        _write_rates(pages)


def _write_head(pages: Pages) -> None:
    """Starts a page."""
    bill = pages.bill
    pages.drawings.append([])
    pages.write(192.9, 17.8, f"{pages.translate('Bill annex')} / Invoice Appendix", LARGE)
    seller = map(pages.translate_start, bill.seller)
    pages.write_lines(RIGHT_PART, 41.8, tuple(seller))
    pages.label_line(RIGHT_PART, 106.3, "Buyer name, address/Customer name, address")
    pages.write_lines(RIGHT_PART, HEAD_TOP, bill.buyer)
    labels = ("Invoiced period/Billing period", "Date of bill/Invoice date", "Bill number/Invoice number")
    for place, label in enumerate(labels):
        pages.label_line(LEFT, HEAD_TOP + LINE * place, label)
    pages.write_lines(VALUE_LEFT, HEAD_TOP, (bill.period, bill.issued, bill.number))
    pages.top = 172.5


def _start_row(pages: Pages, header: str) -> None:
    """Goes to the next row, on a new page if this one is full. A table repeats its header there."""
    pages.top += ROW
    if pages.top > END:
        _write_head(pages)
        _write_header(pages, header)
        pages.top += 13


def _write_heading(pages: Pages, label: str, style: Style = TERM_LABEL, behind: str = "") -> None:
    """Writes a heading, which stays on the page of the lines below it."""
    if pages.top > END - 60:
        _write_head(pages)
    else:
        pages.top += 19.8
    pages.label(HEADING, label, style, behind)


def _start_table(pages: Pages, name: str) -> None:
    pages.top += 21
    _write_header(pages, name)
    pages.top += 3


def _write_header(pages: Pages, name: str) -> None:
    """Writes the labels of the columns. A slash breaks a line, and "@" stands for the currency."""
    first = pages.top
    for left, label in HEADERS[name]:
        printed = pages.translate(label).replace("@", pages.bill.symbol)
        for place, line in enumerate(printed.split("/")):
            top = first + 8.3 * place
            pages.write(left, top, line, CELL_LABEL)
            pages.top = max(top, pages.top)


def _write_services(pages: Pages) -> None:
    bill = pages.bill
    pages.write(LEFT, pages.top, bill.intro)
    # Without the sentence, the first heading stands at its place.
    pages.top += 7.5 if bill.intro else -20.5
    _write_heading(pages, "Fees of the period")
    _write_heading(pages, "Fees of services at SIM level")
    for phone in bill.phones:
        _write_items(pages, phone)
        _write_sums(pages, phone)
    if bill.phones:
        _write_summary(pages)
    else:
        pages.top += 21.4
        pages.label(TABLE, NO_FEES, CELL)
    if bill.notice:
        pages.top += 19.9
        pages.write(TABLE, pages.top, bill.notice)


def _write_items(pages: Pages, phone: MadePhone) -> None:
    _write_heading(pages, "Mobile number", behind=f" {phone.number}")
    _write_heading(pages, "Telecom services", SUBHEADING)
    _start_table(pages, ITEMS)
    for group in phone.groups:
        _write_group(pages, group)
    _start_row(pages, ITEMS)
    pages.label(TABLE, "Total")
    total = map(plain, phone.items_total)
    pages.row(tuple(total), ITEM_RIGHTS[-3:], CELL_LABEL)


def _write_group(pages: Pages, group: MadeGroup) -> None:
    if group.name:
        _start_row(pages, ITEMS)
        pages.write(TABLE, pages.top, group.name, CELL_LABEL)
    for code, items in groupby(group.items, lambda item: item.code):
        _start_row(pages, ITEMS)
        pages.write(TABLE, pages.top, code, CELL_LABEL)
        for item in items:
            _write_item(pages, item)
    if not group.items:
        _start_row(pages, ITEMS)
        pages.label(TABLE, NO_FEES, CELL)


def _write_item(pages: Pages, item: MadeItem) -> None:
    """Writes an item. All lines of its name are on the same page."""
    _start_row(pages, ITEMS)
    first, *rest = item.names
    pages.write(TABLE, pages.top, first)
    pages.write(184.2, pages.top, item.period)
    pages.write(321.6, pages.top, item.unit)
    amounts = map(plain, item.amounts)
    numbers = (item.calls, item.quantity, item.price, item.rate, *amounts)
    pages.row(numbers, ITEM_RIGHTS)
    for line in rest:
        pages.top += 9.9
        pages.write(TABLE, pages.top, line)


def _write_sums(pages: Pages, phone: MadePhone) -> None:
    _write_heading(pages, "All fees at SIM level", SUBHEADING)
    _start_table(pages, SUMS)
    _write_sum(pages, "Telecom services", phone.telecom)
    if any(phone.advance):
        _write_sum(pages, "Advance used (20% VAT)", phone.advance)
    _start_row(pages, SUMS)
    behind = pages.translate("mobile number fees")
    pages.label(TABLE, f"{phone.number} {behind}")
    pages.row(tuple(map(plain, phone.fees)), SUM_RIGHTS, CELL_LABEL)
    if any(phone.advance):
        _write_sum(pages, "Advance left (20% VAT)", ZERO)


def _write_sum(pages: Pages, label: str, amounts: Amounts) -> None:
    _start_row(pages, SUMS)
    pages.label(TABLE, label, CELL)
    pages.row(tuple(map(plain, amounts)), SUM_RIGHTS)


def _write_summary(pages: Pages) -> None:
    _write_heading(pages, "Bill summary")
    _write_heading(pages, "Summary by SIM and by bill")
    _start_table(pages, SUMMARY)
    phones = pages.bill.phones
    total = add_up(phone.telecom for phone in phones)
    advances = add_up(phone.advance for phone in phones)
    for made in phones:
        _write_summary_row(pages, made.number, made.telecom, made.advance)
    _write_summary_row(pages, "Fees in total", total, advances)


def _write_summary_row(pages: Pages, label: str, fees: Amounts, advance: Amounts) -> None:
    _start_row(pages, SUMMARY)
    # The total has the only label without a digit.
    style = CELL if label[-1].isdigit() else CELL_LABEL
    pages.label(TABLE, label, style)
    payable = add_up([fees, advance])
    amounts = (fees.net, NOTHING, *fees, advance.gross, payable.gross)
    pages.row(tuple(map(plain, amounts)), SUMMARY_RIGHTS, style)


def _write_settlement(pages: Pages, current: Decimal) -> None:
    bill = pages.bill
    _write_heading(pages, "Settlement information")
    _start_table(pages, SETTLEMENT)
    if bill.previous:
        number, *others = bill.previous
        first, end = pages.translate("Balance at the last invoice (invoice number:|)").split("|")
        label = f"{first} {number} {end}" if number else ""
        _write_settlement_row(pages, label, *others)
    _write_settlement_row(pages, "Financial settlements")
    for payment in bill.payments:
        _write_settlement_row(pages, *payment)
    rows = [bill.previous, *bill.payments]
    amounts = [row[-1] for row in rows if row]
    remaining = sum(map(parse_number, amounts), NOTHING)
    _write_settlement_row(pages, "Remaining balance", amount=plain(remaining))
    pages.top += ROW
    _write_settlement_row(pages, "Balance of this invoice", amount=plain(current))
    _write_settlement_row(pages, "Closing balance", amount=plain(remaining + current))
    _write_until(pages)


def _write_until(pages: Pages) -> None:
    until = pages.bill.until
    sentence = pages.translate("Payments received and processed until @ are listed here.")
    pages.top += 19.8
    if until:
        pages.write(TABLE, pages.top, sentence.replace("@", until))


def _write_settlement_row(pages: Pages, label: str, day: str = "", amount: str = "") -> None:
    _start_row(pages, SETTLEMENT)
    style = CELL_LABEL if label in BOLD_LABELS else CELL
    pages.label(TABLE, label, style)
    pages.write(411, pages.top, day)
    pages.write_right(570, pages.top, amount, style)


def _write_rates(pages: Pages) -> None:
    _write_heading(pages, "VAT summary")
    pages.top += 21.4
    pages.label(TABLE, "VAT rates of telecom services")
    pages.top -= 11
    _start_table(pages, RATES)
    _write_rate_rows(pages)
    _start_row(pages, RATES)
    pages.label(TABLE, "Total")
    total = add_up(phone.telecom for phone in pages.bill.phones)
    _write_rate(pages, total.net, total.vat, CELL_LABEL)


def _write_rate_rows(pages: Pages) -> None:
    name = pages.translate("VAT rate")
    for rate in list_rates(pages.bill.phones):
        # A rate with one digit stands further on the right.
        left = TABLE if len(rate.rate) > 1 else TABLE + 1.9
        _start_row(pages, RATES)
        pages.write(left, pages.top, f"{rate.rate}% {name}")
        pages.write(232.8, pages.top, rate.code)
        _write_rate(pages, rate.net, rate.vat, CELL)


def _write_rate(pages: Pages, net: Decimal, vat: Decimal, style: Style) -> None:
    pages.row((plain(net), plain(vat)), RATE_RIGHTS, style)
