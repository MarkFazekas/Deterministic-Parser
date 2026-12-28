"""Reads made-up invoices and receipts for the tests of Invoice / Stripe."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_stripe import MadeReceipt, make_receipt

PLAIN = MadeReceipt()
PAYMENTS = (
    ("Payment method", "Date", "Amount paid", "Receipt number"),
    ("Card - 0000", "June 1, 2031", "$90.04", "5005-0001"),
)
RECEIPT = replace(
    PLAIN,
    title="Receipt",
    numbers=(
        ("Invoice number", "MT-501"),
        ("Receipt number", "5005-0001"),
        ("Date paid", "June 1, 2031"),
        ("Payment method", "Card - 0000"),
    ),
    headline="$90.04 paid on June 1, 2031",
    totals=(*PLAIN.totals[:-1], ("Amount paid", "$90.04")),
    notes=(),
    payments=PAYMENTS,
    notice=("The lessons go on.", "End them at any time."),
    footer="5005-0001 \N{MIDDLE DOT} $90.04 paid on June 1, 2031",
)
BANK = replace(
    PLAIN,
    tax_note="",
    bank=(
        ("Account holder", "Maple Test Lessons"),
        ("Bank name", "Pretend Bank"),
        ("Routing number", "000000501"),
        ("Account number", "000000000501"),
        ("SWIFT code", "TEST0501"),
        ("Reference", "MT-501"),
    ),
    mark="",
)


def vary(base: MadeReceipt = PLAIN, /, **changes: Any) -> MadeReceipt:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(base, **changes)


def read_complete(receipt: MadeReceipt) -> Complete:
    return parse_as(Complete, make_receipt(receipt), SHIPPED_LIBRARY)


def read_fields(receipt: MadeReceipt) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(receipt).data.model_dump(mode="json", exclude_none=True, exclude_defaults=True)


def list_warnings(receipt: MadeReceipt) -> list[str]:
    return [warning.code for warning in read_complete(receipt).warnings]


def read_incomplete(receipt: MadeReceipt) -> Incomplete:
    return parse_as(Incomplete, make_receipt(receipt), SHIPPED_LIBRARY)


def list_leftovers(receipt: MadeReceipt) -> list[str]:
    return [leftover.text for leftover in read_incomplete(receipt).leftovers]


def with_total(place: int, label: str = "", amount: str = "") -> MadeReceipt:
    """Changes the label or the amount of one row of the totals."""
    totals = list(PLAIN.totals)
    usual_label, usual_amount = totals[place]
    totals[place] = (label or usual_label, amount or usual_amount)
    return vary(totals=tuple(totals))


def with_extra_total(place: int, label: str, amount: str) -> MadeReceipt:
    """Adds a row to the totals."""
    totals = list(PLAIN.totals)
    totals.insert(place, (label, amount))
    return vary(totals=tuple(totals))


def with_number(place: int, label: str, printed: str) -> MadeReceipt:
    """Changes one of the lines below the title. A place behind the last line adds one."""
    before = PLAIN.numbers[:place]
    after = PLAIN.numbers[place + 1 :]
    return vary(numbers=(*before, (label, printed), *after))


def with_item(description: tuple[str, ...], *numbers: str) -> MadeReceipt:
    """Changes the first item."""
    _, other = PLAIN.items
    quantity, price, rate, amount = numbers
    return vary(items=((description, quantity, price, rate, amount), other))


def list_labelled_lines(receipt: MadeReceipt) -> list[str | None]:
    """Returns the lines of texts that may be a label with a value."""
    warnings = read_complete(receipt).warnings
    return [warning.text for warning in warnings if warning.code == "labelled_line_in_text"]
