"""Finds and reads the purchases, the payments and the payments due, with their totals."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.shift_network.v0001 import payments
from deterministic_parser.schemas.invoice.shift_network.v0001.items import find_items, read_items, understand_items
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import DUES, PAYMENTS
from deterministic_parser.schemas.invoice.shift_network.v0001.mistakes import find_mistakes
from deterministic_parser.schemas.invoice.shift_network.v0001.table import Item, Table, claim_header
from deterministic_parser.schemas.invoice.shift_network.v0001.totals import Totals, read_totals, take_totals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.shift_network.v0001.labels import Labels
    from deterministic_parser.schemas.invoice.shift_network.v0001.sections import Section
    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch


class Tables(NamedTuple):
    """The rows of the tables. Nothing of them is claimed yet."""

    headings: tuple[Text, ...]
    items: Sequence[Item]
    amounts: Sequence[ItemAmounts | None]
    payments: Sequence[payments.Row]
    dues: Sequence[payments.Row]
    totals: Totals

    @property
    def mistakes(self) -> list[Mismatch]:
        """What does not add up."""
        paid = payments.add_up(self.payments)
        due = payments.add_up(self.dues)
        clear = [amounts for amounts in self.amounts if amounts]
        return list(find_mistakes(self.totals, clear, paid, due))

    @property
    def label_texts(self) -> list[Text]:
        """Every text that stands at the place of a label."""
        return [*self.headings, *(row.label for row in self.totals)]


def find_tables(frame: Frame, sections: Sequence[Section]) -> Tables:
    """Finds the rows of the three tables."""
    totals = take_totals(frame, sections)
    purchases, paid, due = sections
    items = find_items(Table(frame, purchases.heading), purchases.lines)
    return Tables(
        headings=tuple(section.heading for section in sections),
        items=items,
        amounts=understand_items(items, totals.currency),
        payments=payments.find_rows(frame, paid.lines),
        dues=payments.find_rows(frame, due.lines),
        totals=totals,
    )


def read_tables(document: Document, labels: Labels, tables: Tables) -> None:
    """Reads the tables whose headings are accepted."""
    header, payments_heading, dues_heading = tables.headings
    claim_header(labels, header)
    read_items(document, tables.items, tables.amounts)
    currency = tables.totals.currency
    if labels.claim(payments_heading, PAYMENTS):
        payments.read_rows(document, payments.PAYMENTS, tables.payments, currency)
    if labels.claim(dues_heading, DUES):
        payments.read_rows(document, payments.DUES, tables.dues, currency)
    read_totals(document, labels, tables.totals)
