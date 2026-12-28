"""Reads made-up receipts for the tests of Invoice / Teachable."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_receipts import MadeReceipt, make_receipt

PLAIN = MadeReceipt()


def vary(**changes: Any) -> MadeReceipt:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain receipt."""
    return replace(PLAIN, **changes)


def read_complete(receipt: MadeReceipt) -> Complete:
    return parse_as(Complete, make_receipt(receipt), SHIPPED_LIBRARY)


def read_fields(receipt: MadeReceipt) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(receipt).data.model_dump(mode="json", exclude_none=True)


def list_leftovers(receipt: MadeReceipt) -> list[str]:
    answer = parse_as(Incomplete, make_receipt(receipt), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]
