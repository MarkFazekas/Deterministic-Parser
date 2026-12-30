"""Reads made-up documents for the tests of Invoice / Libristo."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, ParseResult
from made_libristo import LAST_ROWS, MadeRow, MadeSale, make_sale

if TYPE_CHECKING:
    from collections.abc import Mapping

    Changes = Mapping[int, object]

PLAIN = MadeSale()
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeSale(
    title="Bill",
    order_number="Wish: 4100481",
    issue_date="Written: 2031.05.08",
    supply_date="Handed over: 2031.05.08",
    seller=("From:", *PLAIN.seller[1:]),
    seller_numbers=("Firm mark: 00000081", "Fiscal: XX00000081"),
    buyer=("Payer:", *PLAIN.buyer[1:]),
    buyer_numbers=("Firm mark:", "00-00-000313", "Fiscal: YY00000313"),
    delivery=("Goes to:", *PLAIN.delivery[1:]),
    header=("Goods", "Count", "Levy|part", "Whole sum|before levy", "Whole sum|before levy"),
    last_rows=(
        LAST_ROWS[0]._replace(names=("Porterage - Rowing boat",)),
        LAST_ROWS[1]._replace(names=("Bargain",)),
        LAST_ROWS[2]._replace(names=("Evened",)),
    ),
    summary="Levies \N{EURO SIGN} gathered",
    summary_header=("Levy part", "Bare", "Levy", "Whole sum"),
    total=("Whole sum before levy", "18 000,00 Ft"),
    paid=("Settled before", "-18 000,00 Ft"),
    due=("Left to settle", "0,00 Ft"),
    exchange_date="Worth 2031.05.08:",
    thanks="Come again!",
)
ORDER = MadeSale(
    title="Order",
    number="#4100481",
    order_number="",
    supply_date="",
    carrier="BOAT-3 / 4100481",
    summary="",
    summary_header=(),
    rate=(),
    note=(),
    paid=("", ""),
    due=("", ""),
    exchange_date="",
    exchange_rate="",
    raised=16.2,
)
BOTH = pytest.mark.parametrize("sale", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
ALWAYS_FOREIGN = frozenset(("unknown_label", "unknown_kind"))


def change[Parts: tuple[Any, ...]](parts: Parts, changes: Changes) -> Parts:
    """Puts other parts at some places."""
    changed = list(parts)
    for place, part in changes.items():
        changed[place] = part
    return cast("Parts", tuple(changed))


def vary(sale: MadeSale = PLAIN, /, **changes: Any) -> MadeSale:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(sale, **changes)


def put(sale: MadeSale, name: str, place: int, part: object) -> MadeSale:
    """Changes one part of a field that has several."""
    changed = change(getattr(sale, name), {place: part})
    return replace(sale, **{name: changed})


def swap(sale: MadeSale, name: str, places: tuple[int, int]) -> MadeSale:
    """Exchanges two parts of a field that has several."""
    first, second = places
    parts = getattr(sale, name)
    changes = {first: parts[second], second: parts[first]}
    changed = change(parts, changes)
    return replace(sale, **{name: changed})


def with_item(sale: MadeSale, **changes: Any) -> MadeSale:  # noqa: ANN401 -- the fields have different types
    """Changes the first item."""
    item = sale.items[0]
    return put(sale, "items", 0, item._replace(**changes))


def with_stray(sale: MadeSale, left: float, top: float, text: str) -> MadeSale:
    """Adds a text at a place of the first page."""
    return vary(sale, extra=((left, top, text),))


def _format(number: int, symbol: str) -> str:
    """Prints a number of cents, with a space for each thousand."""
    grouped = f"{number // 100:,}".replace(",", " ")
    return f"{grouped},{number % 100:02} {symbol}"


def with_many_items(sale: MadeSale, count: int) -> MadeSale:
    """Fills pages with items of 100 each, and with last rows of zero."""
    cells = "1|0 %|100,00 Ft|100,00 Ft"
    names = [f"Lantern book {number}" for number in range(count)]
    rows = [MadeRow((name,), "9790000004818", cells) for name in names]
    total = _format(count * 10000, "Ft")
    euros = _format(count * 24, "\N{EURO SIGN}")
    zero = "1|0 %|0,00 Ft|0,00 Ft"
    return vary(
        sale,
        goods=f"__:{count} / Shelf D",
        items=tuple(rows),
        last_rows=tuple(row._replace(cells=zero) for row in sale.last_rows),
        rate=("0 %", euros, "0,00 \N{EURO SIGN}", euros),
        total=(sale.total[0], total),
        paid=(sale.paid[0], f"-{total}"),
    )


def read_complete(sale: MadeSale) -> Complete:
    return parse_as(Complete, make_sale(sale), SHIPPED_LIBRARY)


def read_incomplete(sale: MadeSale) -> Incomplete:
    return parse_as(Incomplete, make_sale(sale), SHIPPED_LIBRARY)


def list_fields(answer: Complete) -> dict[str, Any]:
    """Returns the data as it is in the JSON, without the empty fields."""
    fields = answer.data.model_dump(mode="json", exclude_none=True)
    return {name: field for name, field in fields.items() if field}


def read_fields(sale: MadeSale) -> dict[str, Any]:
    return list_fields(read_complete(sale))


def list_leftovers(sale: MadeSale) -> list[str]:
    return [leftover.text for leftover in read_incomplete(sale).leftovers]


def list_warnings(sale: MadeSale) -> list[str]:
    """Lists the codes, but not those that each document with unknown labels has."""
    usual = ALWAYS_FOREIGN if sale.title == FOREIGN.title else frozenset[str]()
    codes = [warning.code for warning in read_complete(sale).warnings]
    return [code for code in codes if code not in usual]


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    messages = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(messages)


def read_part(sale: MadeSale) -> dict[str, Any]:
    """Returns what is read of a document that is not complete, without the empty fields."""
    fields = read_incomplete(sale).data
    return {name: field for name, field in fields.items() if field}
