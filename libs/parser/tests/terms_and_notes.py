"""Reads made-up receipts for the tests of Invoice / Terms and Notes."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_terms_receipts import MadeReceipt, make_receipt

PLAIN = MadeReceipt()
SUBTOTAL, DISCOUNT, TOTAL = PLAIN.rows
# The state of the layout before the paid amount was printed.
OLD = MadeReceipt(is_old=True, rows=(SUBTOTAL, DISCOUNT), last=TOTAL)


def vary(plain: MadeReceipt = PLAIN, /, **changes: Any) -> MadeReceipt:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a receipt."""
    return replace(plain, **changes)


FREE = "$0.00"
FREE_ROWS = (("Subtotal", FREE),)
EMPTY = vary(items=(), rows=FREE_ROWS, last=("Amount Paid (USD)", FREE))
OLD_EMPTY = vary(EMPTY, is_old=True, last=("Total (USD)", FREE))


def read_complete(receipt: MadeReceipt) -> Complete:
    return parse_as(Complete, make_receipt(receipt), SHIPPED_LIBRARY)


def read_fields(receipt: MadeReceipt) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(receipt).data.model_dump(mode="json", exclude_none=True)


def list_warnings(receipt: MadeReceipt) -> list[str]:
    return [warning.code for warning in read_complete(receipt).warnings]


def list_leftovers(receipt: MadeReceipt) -> list[str]:
    answer = parse_as(Incomplete, make_receipt(receipt), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]
