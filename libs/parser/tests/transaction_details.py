"""Reads made-up pages for the tests of Invoice / Transaction Details."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_transactions import MadeActivity, MadeField, MadeItem, MadeTransaction, make_transaction

if TYPE_CHECKING:
    from collections.abc import Mapping

PLAIN = MadeTransaction()
# A page without the parts that take the most space, so that the others fit.
SHORT = replace(PLAIN, address=(), tracking=(), items=())
NOTE: MadeField = ("Note to Maple Test Goods", ("Please ring twice.",))
AGREEMENT: MadeField = ("Billing Agreement ID", ("B-TEST0AGREEMENT01",))
REASON: MadeField = ("Reason", ("Billing Agreement",))
AMOUNTS = ("-$55,10 USD", "$0,00 USD", "-$55,10 USD")
ACTIVITY: MadeActivity = (
    "03 Oct 2031",
    ("Authorization to Maple Test Goods in", "Placeholder Town"),
    ("Held",),
    AMOUNTS,
)
TILE: Mapping[str, object] = MappingProxyType(
    {"item_id": "7001", "name": "Pottery tile", "quantity": "2", "price": "21.30", "subtotal": "42.60"},
)
BRUSH: Mapping[str, object] = MappingProxyType(
    {"name": "Brush", "quantity": "1", "price": "6.45", "subtotal": "6.45"},
)
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "invoice_number": "T-501",
        "currency": "USD",
        "title": "Payment sent to Maple Test Goods",
        "transaction_date": "2031-10-04",
        "transaction_time": "15:07:08",
        "time_zone": "CET",
        "transaction_type": "Checkout",
        "transaction_id": "TEST0TRANSACTION1",
        "gross_amount": "-55.10",
        "transaction_status": "Completed",
        "billing_address": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "billing_address_status": "Confirmed",
        "items": [TILE, BRUSH],
        "order_total": "49.05",
        "purchase_total": "-49.05",
        "sales_tax": "-3.10",
        "shipping_amount": "-5.20",
        "handling_amount": "0.00",
        "insurance_amount": "0.00",
        "discount": "2.25",
        "gross_amount_in_details": "-55.10",
        "fee_name": "Sample Pay Transaction Fee",
        "transaction_fee": "0.00",
        "net_amount": "-55.10",
        "receiver": "Maple Test Goods",
        "receiver_contact": "https://maple.example\nhello@maple.example",
        "receiver_status": "Verified",
    },
)


def vary(**changes: Any) -> MadeTransaction:  # noqa: ANN401 -- the fields have different types
    """Changes some parts of the plain page."""
    return replace(PLAIN, **changes)


def vary_field(label: str, *lines: str, new_label: str = "") -> MadeTransaction:
    """Changes the value of a field at the top, and maybe its label."""
    names = [name for name, _ in PLAIN.fields]
    fields = list(PLAIN.fields)
    fields[names.index(label)] = (new_label or label, lines)
    return vary(fields=tuple(fields))


def add_fields(*added: MadeField) -> MadeTransaction:
    return vary(fields=(*PLAIN.fields, *added))


def vary_row(label: str, amount: str, new_label: str = "") -> MadeTransaction:
    """Changes a row in the details of the amount."""
    names = [name for name, _ in PLAIN.rows]
    rows = list(PLAIN.rows)
    rows[names.index(label)] = (new_label or label, amount)
    return vary(rows=tuple(rows))


def vary_item(position: int, changed: object) -> MadeTransaction:
    """Changes a cell of the first item."""
    first, *others = PLAIN.items
    cells: Any = list(first)
    cells[position] = changed
    item: MadeItem = tuple(cells)
    return vary(items=(item, *others))


def vary_activity(position: int, changed: object) -> MadeTransaction:
    """Makes a page with one activity in which a cell is changed."""
    cells: Any = list(ACTIVITY)
    cells[position] = changed
    return replace(SHORT, activities=(tuple(cells),))


def without(*names: str) -> dict[str, object]:
    """Returns the fields of the plain page without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def read_complete(made: MadeTransaction) -> Complete:
    return parse_as(Complete, make_transaction(made), SHIPPED_LIBRARY)


def read_fields(made: MadeTransaction) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    fields = read_complete(made).data.model_dump(mode="json", exclude_none=True)
    return {name: field for name, field in fields.items() if field}


def list_warnings(made: MadeTransaction) -> list[str]:
    return [warning.message for warning in read_complete(made).warnings]


def list_leftovers(made: MadeTransaction) -> list[str]:
    answer = parse_as(Incomplete, make_transaction(made), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_left(text: str, changed: MadeTransaction) -> bool:
    """Tells whether a text is in the leftovers, maybe with others."""
    return any(text in leftover for leftover in list_leftovers(changed))
