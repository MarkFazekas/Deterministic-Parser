"""Finds the parts of the invoice before anything is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001.closing import list_total_texts
from deterministic_parser.schemas.invoice.elopage.v0001.labels import INLINE_LABELS, LABELS
from deterministic_parser.schemas.invoice.elopage.v0001.payment import is_payment_page, list_confirmed
from deterministic_parser.schemas.invoice.elopage.v0001.reader import has_label
from deterministic_parser.schemas.invoice.elopage.v0001.sums import find_mistakes
from deterministic_parser.schemas.invoice.elopage.v0001.table import HEADER_HEIGHT, Table, find_table
from deterministic_parser.schemas.invoice.elopage.v0001.top import Top, split_top
from deterministic_parser.schemas.invoice.elopage.v0001.totals import Totals, find_totals

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.check import Header
    from deterministic_parser.schemas.invoice.elopage.v0001.footer import Page
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame
    from deterministic_parser.schemas.sums import Mismatch


class Parts(NamedTuple):
    """The parts of the invoice from top to bottom."""

    top: Top
    table: Table
    totals: Totals
    # The lines of the last page, if that is about the payment.
    payment: Sequence[Text]
    # What stands at the known labels of that page.
    confirmed: Mapping[str, str]
    # What does not add up, or nothing if not all amounts are understood.
    mistakes: Sequence[Mismatch] | None
    # None of the labels is known, and the amounts agree. Then the places say for certain what the labels are.
    is_foreign: bool


def find_parts(frame: Frame, header: Header, pages: Sequence[Page]) -> Parts:
    """Finds the parts."""
    payment = pages[-1].lines
    if len(pages) > 1 and is_payment_page(frame, payment):
        table = find_table(frame, pages[:-1])
    else:
        payment = ()
        table = find_table(frame, pages)
    start = header.line.top - HEADER_HEIGHT * frame.scale
    above = [line for line in pages[0].lines if line.top < start]
    top = split_top(frame, above)
    totals = find_totals(frame, table.closing)
    mistakes = find_mistakes(table.rows, totals)
    agrees = mistakes is not None and not mistakes
    return Parts(
        top=top,
        table=table,
        totals=totals,
        payment=payment,
        confirmed=list_confirmed(frame, payment),
        mistakes=mistakes,
        is_foreign=agrees and not _has_known_label(top, table, totals, pages),
    )


def _has_known_label(top: Top, table: Table, totals: Totals, pages: Sequence[Page]) -> bool:
    """Tells whether any label of the invoice itself is known, also one at the place of another.

    The payment page does not count: it has some English labels in every language.
    """
    page_texts = [page.text for page in pages]
    texts = list_total_texts(totals, page_texts)
    texts.extend(table.headers[0].values())
    if top.title:
        texts.append(top.title)
    if any(map(_is_label, texts)):
        return True
    lines = (*top.above, *top.below)
    return any(has_label(line, *INLINE_LABELS) for line in lines)


def _is_label(text: Text) -> bool:
    return any(label.resembles(text.text) for label in LABELS)
