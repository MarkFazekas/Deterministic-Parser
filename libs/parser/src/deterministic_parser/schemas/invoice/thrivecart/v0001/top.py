"""Finds the parts above the table: two columns, whose lines have fixed distances.

On the right are the date, the seller, the number of the invoice, and the total. The buyer is on the left, beside the
total, or beside the number if the seller is not there. The longest text of each row moves what is below it. So a line
that does not belong to a text is noticed, unless it is where the next line of a shorter text would be.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import INDENT, TOLERANCE, USUAL_SIZE

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines

SMALL_SIZE = 7.8
# Where the right column starts.
COLUMN = 228.7
HEADLINE = r"^Total \([A-Z]{3}\)$"
NUMBER_LINE = r"^Invoice(?:\s[0-9]|$)"
# From the top of one line to the top of the next.
LINE = 12
DATE_TO_COMPANY = 18
DATE_TO_NUMBER = 14.3
LABEL_TO_BLOCK = (15.1, 15.7)
SELLER_TO_NUMBER = 24
NUMBER_TO_BILLING = 3.7
ROW_TO_HEADLINE = 34.6
# From the last line of the buyer, of the payment method and of the total to the header of the table.
BILLING_TO_HEADER = 52.4
PAID_TO_HEADER = 54.3
AMOUNT_TO_HEADER = 59.5


class Billing(NamedTuple):
    """The label of the buyer and the lines below it."""

    label: Text
    lines: Lines


class Top(NamedTuple):
    """The texts above the table; those that are not there are empty."""

    date: Text | None
    company: Text | None
    seller: Lines
    # The line with the label, and more lines if the number is very long.
    number: Lines
    headline: Text
    amount: Text
    paid: Lines
    billing: Billing | None


def find_top(frame: Frame, header: Text, page: Text) -> Top | None:
    """Finds the texts, if all of them are at their places."""
    above = page.within(bottom=header.top)
    left, right = above.cut_before(frame.place(COLUMN))
    top = _split(frame, right.lines, left.lines)
    if top is None or not _is_upper_row_clear(frame, top):
        return None
    return top if _is_lower_row_clear(frame, header, top) else None


def _split(frame: Frame, right: Lines, left: Lines) -> Top | None:
    """Tells the texts of the right column apart by the total, by the number and by the size of the date."""
    headline = _find_last(right, HEADLINE)
    above = right[:headline]
    below = right[headline + 1 :]
    has_date = bool(above) and frame.is_text(above[0], SMALL_SIZE)
    upper = above[has_date:]
    number = _find_last(upper, NUMBER_LINE)
    if not below or number == len(upper):
        return None
    seller = upper[:number]
    return Top(
        date=above[0] if has_date else None,
        company=seller[0] if seller else None,
        seller=seller[1:],
        number=upper[number:],
        headline=right[headline],
        amount=below[0],
        paid=below[1:],
        billing=Billing(left[0], left[1:]) if left else None,
    )


def _find_last(lines: Lines, pattern: str) -> int:
    """Returns the place of the last line with a pattern, or the end if there is none."""
    found = [line.search(pattern) for line in lines]
    places = [place for place, line in enumerate(found) if line]
    return places[-1] if places else len(lines)


def _is_upper_row_clear(frame: Frame, top: Top) -> bool:
    """Tells whether everything is in its place down to the total."""
    if not _is_date_clear(frame, top):
        return False
    if top.company and not _is_seller(frame, top.company, top):
        return False
    lasts = [(top.number[-1], ROW_TO_HEADLINE)]
    if top.billing:
        if not _is_billing(frame, top, top.billing):
            return False
        if not top.company:
            lasts.append((top.billing.lines[-1], ROW_TO_HEADLINE))
    return _ends_row(frame, top.headline, lasts)


def _is_lower_row_clear(frame: Frame, header: Text, top: Top) -> bool:
    """Tells whether the table starts where the longest text above it lets it start."""
    lasts = [(top.amount, AMOUNT_TO_HEADER)]
    if top.paid:
        lasts = [(top.paid[-1], PAID_TO_HEADER)]
    if top.company and top.billing:
        lasts.append((top.billing.lines[-1], BILLING_TO_HEADER))
    return _ends_row(frame, header, lasts)


def _ends_row(frame: Frame, below: Text, lasts: Iterable[tuple[Text, float]]) -> bool:
    """Tells whether a line is where the longest of the texts above it lets it be."""
    rests = [_measure_rest(frame, below, *last) for last in lasts]
    return abs(min(rests)) <= TOLERANCE


def _measure_rest(frame: Frame, below: Text, last: Text, distance: float) -> float:
    """Measures how much more space there is than the usual distance."""
    return frame.measure(last, below) - distance


def _is_date_clear(frame: Frame, top: Top) -> bool:
    if top.date is None:
        return True
    if not frame.ends_at(top.date, INDENT):
        return False
    if top.company:
        return frame.follows(top.date, top.company, DATE_TO_COMPANY)
    return frame.follows(top.date, top.number[0], DATE_TO_NUMBER)


def _is_seller(frame: Frame, label: Text, top: Top) -> bool:
    lines = top.seller
    if not _is_block(frame, label, lines):
        return False
    if not frame.are_right([label, *lines]):
        return False
    return frame.follows(lines[-1], top.number[0], SELLER_TO_NUMBER)


def _is_billing(frame: Frame, top: Top, billing: Billing) -> bool:
    """Tells whether the buyer is beside the total, or beside the number if that has no seller above it."""
    label, lines = billing
    if not _is_block(frame, label, lines):
        return False
    texts = (label, *lines)
    if not all(frame.starts_at(text, 0) for text in texts):
        return False
    if top.company:
        return frame.follows(top.headline, label, 0)
    return frame.follows(top.number[0], label, NUMBER_TO_BILLING)


def _is_block(frame: Frame, label: Text, lines: Lines) -> bool:
    """Tells whether lines without a gap stand below a label."""
    if not lines or not frame.is_text(label, USUAL_SIZE):
        return False
    is_near = frame.follows(label, lines[0], *LABEL_TO_BLOCK)
    return is_near and frame.is_block(lines, USUAL_SIZE, LINE)
