"""Reads the headline, which repeats the amount and the date, the link below it, and the text above the table."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE, squash
from deterministic_parser.schemas.invoice.stripe.v0001.labelled_lines import starts_with_label, warn_about
from deterministic_parser.schemas.invoice.stripe.v0001.labels import INVOICE

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame, Top
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind
    from deterministic_parser.schemas.invoice.stripe.v0001.totals import Totals

LINK = "Pay online"
# In units of the usual font size, from the top of one line to the top of the next.
TO_LINK = 2.75
LINK_TO_MEMO = 2.75
# The place of the link stays empty on an invoice without one, but not on a receipt.
HEADLINE_TO_MEMO = 5.55
RECEIPT_TO_MEMO = 2.75
MEMO_TO_HEADER = (3.7, 4.3)
TEXT_DISTANCES = (LINE, 2 * LINE, 3 * LINE)


def read_link_and_memo(document: Document, top: Top, header: Text, kind: Kind) -> None:
    """Reads what is between the headline and the first line of the header of the table."""
    frame = top.frame
    below = document.pages[0].within(top=top.headline.bottom)
    lines = list(below.within(bottom=header.top).lines)
    above, distance = top.headline, RECEIPT_TO_MEMO
    if kind is INVOICE:
        distance = HEADLINE_TO_MEMO
        if lines and _is_link(frame, above, lines[0]):
            document.fixed_text(lines[0], LINK)
            above, *lines = lines
            distance = LINK_TO_MEMO
    if not lines or not frame.follows(above, lines[0], distance):
        return
    if _is_memo(frame, lines, header):
        document.data.read("memo", *lines)
        warn_about(document, filter(starts_with_label, lines))


def repeat_headline(kind: Kind, totals: Totals, printed: Mapping[str, str]) -> str:
    """Returns what the headline has to say, such as `$64.90 USD due March 9, 2027`."""
    words = (totals.last_amount, kind.headline, printed.get(kind.date, ""))
    return " ".join(filter(None, words))


def read_headline(document: Document, headline: Text, expected: str) -> None:
    """Reads the headline, if it says the same as the totals and the date."""
    if squash(headline.text) == squash(expected):
        document.variable_text("headline", headline)


def _is_link(frame: Frame, headline: Text, line: Text) -> bool:
    is_near = frame.follows(headline, line, TO_LINK)
    return is_near and line.text == LINK and frame.is_text(line)


def _is_memo(frame: Frame, lines: Sequence[Text], header: Text) -> bool:
    """Tells whether the lines are one text that ends right above the table."""
    nearest, furthest = MEMO_TO_HEADER
    is_above = nearest <= frame.measure(lines[-1], header) <= furthest
    are_texts = all(map(frame.is_text, lines))
    return is_above and are_texts and frame.is_block(lines, *TEXT_DISTANCES)
