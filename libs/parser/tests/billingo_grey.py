"""Reads made-up documents for the tests of Invoice / billingo in its older design with grey lines."""

from billingo_designs import Reader
from made_billingo_grey import MadeInvoice, make_invoice

DESIGN = Reader(MadeInvoice(), make_invoice)
PLAIN = DESIGN.plain
KITE = DESIGN.row
vary = DESIGN.vary
vary_row = DESIGN.vary_row
change_number = DESIGN.change_number
read_complete = DESIGN.read_complete
read_fields = DESIGN.read_fields
list_warnings = DESIGN.list_warnings
read_incomplete = DESIGN.read_incomplete
list_leftovers = DESIGN.list_leftovers
is_unknown = DESIGN.is_unknown
