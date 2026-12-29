"""Reads made-up pages with the older design of Invoice / Transaction Details for its tests."""

from dataclasses import replace
from itertools import compress
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_boxed_transactions import MadeBoxedTransaction, make_boxed_transaction
from transaction_details import FIELDS

if TYPE_CHECKING:
    from made_transactions import MadeField, MadeItem

PLAIN = MadeBoxedTransaction()
# A page without the parts that take the most space, so that the others fit.
SHORT = replace(PLAIN, address=(), tracking=(), items=())
MOMENT = ("04 October 2031 at 3:07:08", "PM CET")
VERSION = "0002"


def vary(**changes: Any) -> MadeBoxedTransaction:  # noqa: ANN401 -- the fields have different types
    """Changes some parts of the plain page."""
    return replace(PLAIN, **changes)


def vary_field(label: str, *lines: str, new_label: str = "") -> MadeBoxedTransaction:
    """Changes the value of a field at the top, and maybe its label."""
    fields = list(PLAIN.fields)
    fields[_find_field(label)] = (new_label or label, lines)
    return vary(fields=tuple(fields))


def _find_field(label: str) -> int:
    names = [name for name, _ in PLAIN.fields]
    return names.index(label)


def leave_out_fields(*labels: str) -> MadeBoxedTransaction:
    """Leaves out some fields, so that the next ones and the gross amount move up."""
    places = set(map(_find_field, labels))
    kept = (place not in places for place in range(len(PLAIN.fields)))
    fields = compress(PLAIN.fields, kept)
    moved = sum(place < PLAIN.gross_place for place in places)
    return vary(fields=tuple(fields), gross_place=PLAIN.gross_place - moved)


def add_fields(*added: MadeField) -> MadeBoxedTransaction:
    return vary(fields=(*PLAIN.fields, *added))


def vary_row(label: str, amount: str, new_label: str = "") -> MadeBoxedTransaction:
    """Changes a row in the details of the amount."""
    names = [name for name, _ in PLAIN.rows]
    rows = list(PLAIN.rows)
    rows[names.index(label)] = (new_label or label, amount)
    return vary(rows=tuple(rows))


def vary_item(position: int, changed: object) -> MadeBoxedTransaction:
    """Changes a cell of the first item."""
    first, *others = PLAIN.items
    cells: Any = list(first)
    cells[position] = changed
    item: MadeItem = tuple(cells)
    return vary(items=(item, *others))


def without(*names: str) -> dict[str, object]:
    """Returns the fields of the plain page, which are those of the other design, without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def read_complete(made: MadeBoxedTransaction) -> Complete:
    answer = parse_as(Complete, make_boxed_transaction(made), SHIPPED_LIBRARY)
    assert answer.schema_version.version == VERSION
    return answer


def read_fields(made: MadeBoxedTransaction) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    fields = read_complete(made).data.model_dump(mode="json", exclude_none=True)
    return {name: field for name, field in fields.items() if field}


def list_warnings(made: MadeBoxedTransaction) -> list[str]:
    return [warning.message for warning in read_complete(made).warnings]


def is_left(text: str, made: MadeBoxedTransaction) -> bool:
    """Tells whether a text is in the leftovers of an incomplete parse, maybe with others."""
    answer = parse_as(Incomplete, make_boxed_transaction(made), SHIPPED_LIBRARY)
    return any(text in leftover.text for leftover in answer.leftovers)
