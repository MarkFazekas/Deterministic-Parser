"""Finds the tables and the notes, which follow each other over all pages, and their numbers."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.amounts import (
    Numbers,
    understand_amounts,
    understand_details,
    understand_item,
    understand_office,
    understand_rate,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.items import RawItems, find_items
from deterministic_parser.schemas.invoice.postal_services.v0001.notes import Notes, find_notes
from deterministic_parser.schemas.invoice.postal_services.v0001.office_check import OfficeSums
from deterministic_parser.schemas.invoice.postal_services.v0001.office_rows import AGREEMENT, NET
from deterministic_parser.schemas.invoice.postal_services.v0001.offices import Offices, find_offices
from deterministic_parser.schemas.invoice.postal_services.v0001.totals import Totals, find_start, find_totals
from deterministic_parser.schemas.invoice.postal_services.v0001.values import (
    count_decimals,
    make_amount_parser,
    parse_number,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.items import ItemTable

NO_OFFICES = Offices(None, None, ())
NO_NOTES = Notes((), ())


class Body(NamedTuple):
    """Everything from the header of the items on. What is not found is missing or empty."""

    table: ItemTable
    items: RawItems
    totals: Totals | None
    offices: Offices
    notes: Notes

    @property
    def decimals(self) -> int:
        """The number of decimals of all amounts, as the grand total or the first item has them."""
        if self.totals and self.totals.grand_total:
            return count_decimals(self.totals.grand_total["total"].text)
        printed = [item.numbers["gross"].text for item in self.items.rows]
        return max(map(count_decimals, printed), default=0)

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        headers = [self.table.header, self.table.second_header]
        if self.totals:
            headers.append(self.totals.header)
            ends = [self.totals.total, self.totals.grand_total]
            yield from (cells["rate"] for cells in ends if cells)
        for table in (self.offices.offices, self.offices.details):
            if table:
                headers.append(table.header)
                yield table.title
        for header in headers:
            yield from header.cells.values()


def find_body(table: ItemTable, pages: Sequence[Text]) -> Body:
    """Finds the parts one after the other. Below one that is not as it should be, nothing is certain."""
    start = find_start(table.lines)
    if start is None:
        items = find_items(table, len(table.lines))
        return Body(table, items, None, NO_OFFICES, NO_NOTES)
    items = find_items(table, start)
    before = [table.rules[0], *table.lines[:start]]
    totals = find_totals(before[-1], table.lines[start:])
    offices, notes = _find_end(totals, pages)
    return Body(table, items, totals, offices, notes)


def _find_end(totals: Totals, pages: Sequence[Text]) -> tuple[Offices, Notes]:
    """Finds what stands below the totals. It starts a new page."""
    rest = totals.rest
    if not totals.grand_total or not rest:
        return NO_OFFICES, NO_NOTES
    if rest[0].page != totals.grand_total["total"].page + 1:
        return NO_OFFICES, NO_NOTES
    offices = find_offices(rest, pages)
    last = offices.details.total.get(AGREEMENT) if offices.details else None
    if offices.offices and last is None:
        return offices, NO_NOTES
    return offices, find_notes(last, offices.rest, pages)


def understand_numbers(body: Body) -> Numbers | None:
    """Understands the numbers of the items and the totals, or none if one of them is not certain."""
    totals = body.totals
    if totals is None or not totals.grand_total or not body.items.are_all:
        return None
    decimals = body.decimals
    items = [understand_item(item, decimals) for item in body.items.rows]
    rates = [understand_rate(cells, decimals) for cells in totals.rates]
    total = understand_amounts(totals.total, decimals)
    grand_total = parse_number(totals.grand_total["total"].text)
    if total is None or grand_total is None:
        return None
    if None in items or None in rates:
        return None
    known = [item for item in items if item]
    return Numbers(known, list(filter(None, rates)), total, grand_total, decimals)


def understand_offices(body: Body) -> OfficeSums | None:
    """Understands the numbers of both tables of the post offices, or none if one of them is not certain."""
    first, second, _ = body.offices
    if not first or not second or not first.are_all or not second.are_all:
        return None
    decimals = body.decimals
    offices = [understand_office(row, decimals) for row in first.rows]
    details = [understand_details(row, decimals) for row in second.rows]
    total = make_amount_parser(decimals)(second.total[NET].text)
    if total is None or None in offices or None in details:
        return None
    known = [office for office in offices if office]
    return OfficeSums(known, list(filter(None, details)), total, decimals)
