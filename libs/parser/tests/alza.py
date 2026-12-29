"""Reads made-up documents for the tests of Invoice / alza."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, UnknownLayout, parse_pdf
from made_alza import CREDIT_ROW, ORIGINAL, PRICE_CUT, MadeInvoice, MadeRow, make_invoice

if TYPE_CHECKING:
    from made_alza import Lines, Pairs

PLAIN = MadeInvoice()
KITE = MadeRow()
CREDIT = MadeInvoice(
    words={"title": "Credit note", "subtitle": ""},
    number=" - KTC-2032-9",
    details=ORIGINAL,
    rows=(CREDIT_ROW,),
    gross_total="-3 600,00 HUF",
    total="-3 600,00 HUF",
    # They have no minus.
    rates=(("20 %", "3 000,00", "600,00"),),
    payment_note="",
    erasure_codes=(),
    note=(),
    has_signature=True,
    offers=(),
    advertisement=(),
)


def vary(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain document."""
    return replace(PLAIN, **changes)


def vary_row(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some cells of the first row."""
    return vary(rows=(replace(KITE, **changes), PRICE_CUT))


def change_number(place: int, printed: str) -> Lines:
    """Changes one of the numbers of the first row."""
    numbers = list(KITE.numbers)
    numbers[place] = printed
    return tuple(numbers)


def change_pair(pairs: Pairs, word: str, text: str) -> Pairs:
    """Changes the value of one of the rows at the left."""
    changed = {**dict(pairs), word: text}
    return tuple(changed.items())


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]


def is_unknown(invoice: MadeInvoice) -> bool:
    """Tells whether no schema reads the document, which is as safe as a leftover."""
    return isinstance(parse_pdf(make_invoice(invoice), SHIPPED_LIBRARY), UnknownLayout)
