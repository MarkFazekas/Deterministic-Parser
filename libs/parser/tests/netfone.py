"""Reads made-up documents for the tests of Invoice / Netfone."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_netfone import ROWS, MadeBill, MadeRow, make_bill

if TYPE_CHECKING:
    from deterministic_parser import ParseResult

PLAIN = MadeBill()
# What the labels in the rows are in the document below.
WORDS = (
    ("Contract", "Bargain"),
    ("Phone number:", "Line:"),
    ("Total", "Together"),
    ("total", "together"),
    ("Rounding difference", "Evened"),
)


def translate(name: str) -> str:
    """Puts unknown labels in the place of the known ones."""
    for known, unknown in WORDS:
        name = name.replace(known, unknown)
    return name


def _translate_row(row: MadeRow) -> MadeRow:
    return row._replace(name=translate(row.name))


# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeBill(
    title="BILL",
    customer="Client code: 700501",
    copy_note="First sheet, leaf {page}/{count}",
    seller=(
        *PLAIN.seller[:2],
        "Keeper of money: Pretend Bank",
        PLAIN.seller[3],
        "Fiscal code: 00000071-0-00",
    ),
    contact=("Reach us:", "Ring: +000 000 0071", "Letters: lamp@example.org", "Pages: www.example.org"),
    buyer="Payer:",
    buyer_lines=(*PLAIN.buyer_lines[:3], "Fiscal code: 00000501-0-00"),
    terms=("Client code", "Handed over", "Written", "Settle until", "Settled by", "Mark"),
    header=("Thing", "Levy (%)", "Count", "One costs", "Bare (Ft)", "Levy", "Whole (Ft)"),
    rows=tuple(map(_translate_row, ROWS)),
    net=("Bare worth", "443"),
    tax_summary="Levies:",
    rates=(
        ("0% bare part", "-100Ft", "Levy", "0"),
        ("8% bare part", "101Ft", "Levy", "8"),
        ("20% bare part", "442Ft", "Levy", "88"),
    ),
    gross=("Whole worth:", "539"),
    words="thus -five hundred thirty-nine Ft-",
    payable=("Left to settle:", "539"),
    footnote="",
)
BOTH = pytest.mark.parametrize("bill", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
USUAL = ("unknown_label", "unknown_kind", "dates_by_order")


def vary(bill: MadeBill = PLAIN, **changes: Any) -> MadeBill:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(bill, **changes)


def put(bill: MadeBill, field: str, place: int, part: Any) -> MadeBill:  # noqa: ANN401 -- a text, a row or a line
    """Changes one part of a field that has several."""
    parts = list(getattr(bill, field))
    parts[place] = part
    return vary(bill, **{field: tuple(parts)})


def exchange(bill: MadeBill, field: str, places: tuple[int, int]) -> MadeBill:
    """Exchanges two parts of a field."""
    parts = getattr(bill, field)
    first, second = places
    changed = put(bill, field, first, parts[second])
    return put(changed, field, second, parts[first])


def leave_out(bill: MadeBill, *places: int) -> MadeBill:
    """Leaves out some rows."""
    rows = list(bill.rows)
    for place in sorted(places, reverse=True):
        rows.pop(place)
    return vary(bill, rows=tuple(rows))


def change_cells(bill: MadeBill, place: int, cells: str) -> MadeBill:
    """Changes the texts of a row behind the first column."""
    row = bill.rows[place]._replace(cells=cells)
    return put(bill, "rows", place, row)


def change_name(bill: MadeBill, place: int, name: str) -> MadeBill:
    """Changes the text in the first column of a row."""
    row = bill.rows[place]._replace(name=name)
    return put(bill, "rows", place, row)


def read_complete(bill: MadeBill) -> Complete:
    return parse_as(Complete, make_bill(bill), SHIPPED_LIBRARY)


def read_incomplete(bill: MadeBill) -> Incomplete:
    return parse_as(Incomplete, make_bill(bill), SHIPPED_LIBRARY)


def list_fields(answer: Complete | Incomplete) -> dict[str, Any]:
    """Returns the data of any parse as it is in the JSON, without the empty fields."""
    if isinstance(answer, Complete):
        return answer.data.model_dump(mode="json", exclude_none=True)
    fields = answer.data.items()
    return {name: found for name, found in fields if found is not None}


def read_fields(bill: MadeBill) -> dict[str, Any]:
    """Returns the data of a complete parse."""
    return list_fields(read_complete(bill))


def list_warnings(bill: MadeBill) -> list[str]:
    """Lists the codes, but not those that each document with unknown labels has."""
    codes = [warning.code for warning in read_complete(bill).warnings]
    usual = USUAL if bill.title == FOREIGN.title else ()
    return [code for code in codes if code not in usual]


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    found = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(found)


def read_messages(bill: MadeBill, code: str) -> str:
    """Joins the messages of one kind of warning of a complete parse."""
    return find_messages(read_complete(bill), code)


def list_leftovers(bill: MadeBill) -> list[str]:
    leftovers = read_incomplete(bill).leftovers
    return [leftover.text for leftover in leftovers]
