"""Reads made-up documents for the tests of Invoice / billingo in its blue design."""

from typing import TYPE_CHECKING

from billingo_designs import Reader
from made_billingo import MadeRow
from made_billingo_blue import MadeInvoice, make_invoice

if TYPE_CHECKING:
    from made_billingo import Lines

DESIGN = Reader(MadeInvoice(), make_invoice)
PLAIN = DESIGN.plain
LANTERN = DESIGN.row
vary = DESIGN.vary
vary_row = DESIGN.vary_row
change_number = DESIGN.change_number
read_complete = DESIGN.read_complete
read_fields = DESIGN.read_fields
list_warnings = DESIGN.list_warnings
read_incomplete = DESIGN.read_incomplete
list_leftovers = DESIGN.list_leftovers
is_unknown = DESIGN.is_unknown


def make_single(numbers: Lines, net: str, vat: str, total: str) -> MadeInvoice:
    """Makes a document with one row."""
    rates = ((f"{numbers[3]} {{rate_line}}", vat),)
    row = MadeRow(numbers=numbers)
    return vary(rows=(row,), rates=rates, net_total=net, total=total)
