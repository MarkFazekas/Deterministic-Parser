"""Finds all parts of an invoice by their places, before anything is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.exotic_india.v0001.addresses import find_addresses, find_labels
from deterministic_parser.schemas.invoice.exotic_india.v0001.rows import find_rows
from deterministic_parser.schemas.invoice.exotic_india.v0001.top import find_top

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.addresses import Addresses
    from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import Start
    from deterministic_parser.schemas.invoice.exotic_india.v0001.rows import Rows
    from deterministic_parser.schemas.invoice.exotic_india.v0001.top import Top


class Parts(NamedTuple):
    """The parts from top to bottom."""

    start: Start
    top: Top
    rows: Rows
    addresses: Addresses | None

    def list_labels(self) -> list[Text]:
        """Lists the texts that are, or start with, a label. Together they tell whether the language is known."""
        addresses = self.addresses[:2] if self.addresses else ()
        rows = (*self.rows.items, *self.rows.totals)
        return [
            self.start.title,
            *self.top.prose.greeting[:1],
            *self.top.number[:1],
            self.start.heading,
            *(row.last_line for row in rows),
            *addresses,
        ]


def find_parts(start: Start, lines: Sequence[Text]) -> Parts:
    """Finds the parts in the lines of all pages."""
    _, title, heading = start
    place = lines.index(heading)
    above = lines[lines.index(title) + 1 : place]
    below = lines[place + 1 :]
    end = find_labels(start.frame, below)
    rows = find_rows(start.frame, heading, below[:end])
    last = rows.totals[-1].last_line if rows.totals else heading
    addresses = find_addresses(start.frame, last, below[end:])
    return Parts(start, find_top(start, above), rows, addresses)
