"""Reads made-up receipts for the tests of Invoice / Purchase Confirmed."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_purchases import MadePurchase, make_purchase

PLAIN = MadePurchase()
# The parts with a label of their own, in the order of their columns.
COLUMNS = ("buyer", "day", "number", "transaction", "payment")


def vary(**changes: Any) -> MadePurchase:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain receipt."""
    return replace(PLAIN, **changes)


def leave_out(*missing: str) -> MadePurchase:
    """Makes a receipt without some parts; a column without a text has no label."""
    labels = list(PLAIN.labels)
    for column in missing:
        if column in COLUMNS:
            labels[COLUMNS.index(column)] = ""
    return vary(labels=tuple(labels), **dict.fromkeys(missing, ()))


def read_complete(purchase: MadePurchase) -> Complete:
    return parse_as(Complete, make_purchase(purchase), SHIPPED_LIBRARY)


def read_fields(purchase: MadePurchase) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(purchase).data.model_dump(mode="json", exclude_none=True)


def list_warnings(purchase: MadePurchase) -> list[str]:
    return [warning.code for warning in read_complete(purchase).warnings]


def list_leftovers(purchase: MadePurchase) -> list[str]:
    answer = parse_as(Incomplete, make_purchase(purchase), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_left(text: str, changed: MadePurchase) -> bool:
    """Tells whether a text is in the leftovers, maybe with others."""
    return any(text in leftover for leftover in list_leftovers(changed))
