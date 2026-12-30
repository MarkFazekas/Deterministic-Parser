"""Checks what Invoice / Netfone says about amounts that do not agree."""

import pytest
from deterministic_parser.schemas.sums import MISTAKE
from made_netfone import ROWS, MadeBill
from netfone import (
    BOTH,
    FOREIGN,
    PLAIN,
    change_cells,
    leave_out,
    list_fields,
    list_warnings,
    put,
    read_fields,
    read_incomplete,
    read_messages,
)

CALL = 5
PRICES = ("3:30 min|30", "3:30 min|50", "3:30 min|-40", "3:30 min|0")


@BOTH
def test_usual_document_has_no_warning(bill: MadeBill) -> None:
    assert not list_warnings(bill)


@BOTH
def test_call_is_read_as_printed(bill: MadeBill) -> None:
    # 3:30 minutes for 40 are 140, but each call is counted by itself.
    call = read_fields(bill)["items"][1]
    printed = [call[name] for name in ("duration", "unit", "net")]

    assert printed == ["3:30", "min", "142"]
    assert "quantity" not in call


@BOTH
@pytest.mark.parametrize("call", ["33:30 min|40", "0:05 min|40", "2:30 min|40", "4:30 min|40", *PRICES])
def test_duration_that_does_not_fit(bill: MadeBill, call: str) -> None:
    changed = change_cells(bill, CALL, f"20|{call}|142|28,4|170,4")

    assert list_warnings(changed) == ["duration_doubtful"]
    assert "nothing proves the duration" in read_messages(changed, "duration_doubtful")


@BOTH
@pytest.mark.parametrize("call", ["3:27 min|40", "3:39 min|40", "0:01 min|1 400"])
def test_duration_that_is_near_enough(bill: MadeBill, call: str) -> None:
    # Six seconds of a short call, or a tenth of a long one, can come from the rounding.
    changed = change_cells(bill, CALL, f"20|{call}|142|28,4|170,4")

    assert not list_warnings(changed)


def test_amounts_of_a_call_are_checked() -> None:
    changed = change_cells(PLAIN, CALL, "20|3:30 min|40|142|28,5|170,4")
    messages = read_messages(changed, MISTAKE)

    assert "The VAT rate of item 2 gives" in messages
    assert "The net amount and the VAT of item 2 add up to" in messages


def test_quantity_is_checked() -> None:
    changed = change_cells(PLAIN, 3, "20|3 pcs|150|300|60|360")

    # The VAT and the gross amount agree with the net amount.
    assert "The unit price of item 1 times its quantity is 450" in read_messages(changed, MISTAKE)


@pytest.mark.parametrize("place", [6, 11, 14])
def test_subtotal_that_does_not_fit(place: int) -> None:
    net, vat, _ = ROWS[place].texts
    changed = change_cells(PLAIN, place, f"{net}|{vat}|777,55")
    messages = read_messages(changed, MISTAKE)

    assert "The gross amounts of the items of" in messages
    assert "but the subtotal is 777.55." in messages


@pytest.mark.parametrize("change", ["item", "subtotal", "rate"])
def test_unknown_language_needs_right_sums(change: str) -> None:
    label, _, *vat = FOREIGN.rates[1]
    bills = {
        "item": change_cells(FOREIGN, 3, "20|3 pcs|150|300|60|360"),
        "subtotal": change_cells(FOREIGN, 6, "443|88,4|531,4"),
        "rate": put(FOREIGN, "rates", 1, (label, "105Ft", *vat)),
    }

    fields = list_fields(read_incomplete(bills[change]))

    assert not {"items", "total", "contracts"} & set(fields)


def test_missing_rounding_is_reported() -> None:
    assert MISTAKE in list_warnings(leave_out(PLAIN, 15))
