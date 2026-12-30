"""Tests of what billzone reads with a warning: numbers of another form, and words that change what a document is."""

from typing import TYPE_CHECKING

import pytest
from billzone import list_warnings, make_single, read_complete, read_fields, vary

if TYPE_CHECKING:
    from made_billzone import MadeInvoice

UNUSUAL = "unusual_number"
MESSAGE = "unknown_message"
AMBIGUOUS = "ambiguous_number"
VOID_ADDRESS = ("90009 Test Village", "CANCELLED")


def make_free(quantity: str) -> MadeInvoice:
    """Makes a document with one item that costs nothing."""
    numbers = (quantity, "pcs", "0.00", "0.00", "20%", "0.00", "0.00")
    return make_single(numbers, ("20%", "0", "0", "0"))


@pytest.mark.parametrize(
    ("name", "number"),
    [
        ("tax_number", "90000009-9-997"),
        ("tax_number", "900000097-9-99"),
        ("vat_id", "EX900000097"),
        ("vat_id", "EX90000009X"),
        ("code", "G-909PAID"),
        ("code", "G-909x"),
        ("code", "5G-909"),
        ("code", "G-X909"),
    ],
)
def test_unusual_number_of_the_customer_warns(name: str, number: str) -> None:
    changed = vary(customer=((name, number),))

    assert list_warnings(changed) == [UNUSUAL]


@pytest.mark.parametrize(
    "number", ["GN-7Paid", "7PAID", "GN_7", "GN.7", "5GN-2031-07", "GN-2031PAID-07", "GN-2031-PAID07"]
)
def test_unusual_invoice_number_warns(number: str) -> None:
    changed = vary(details=(("number", number),))

    assert read_fields(changed)["invoice_number"] == number
    assert list_warnings(changed) == [UNUSUAL]


@pytest.mark.parametrize("number", ["GN-7", "GN00000007", "2031/7", "7", "GN-2031-07"])
def test_usual_invoice_number_has_no_warning(number: str) -> None:
    assert not list_warnings(vary(details=(("number", number),)))


@pytest.mark.parametrize("number", ["70000007-7-777", "700000077", "EX700000077"])
def test_unusual_number_of_the_seller_warns(number: str) -> None:
    changed = vary(codes=("gnomes.example.com", number))

    assert read_fields(changed)["seller_numbers"] == number
    assert list_warnings(changed) == [UNUSUAL]


@pytest.mark.parametrize("line", ["CANCELLED", "Void", "This invoice is void.", "Already settled"])
def test_word_about_the_state_in_a_comment_warns(line: str) -> None:
    changed = vary(comment=("One.", line))
    warnings = read_complete(changed).warnings

    assert read_fields(changed)["comment"] == f"One.\n{line}"
    assert [warning.code for warning in warnings] == [MESSAGE]
    assert line in warnings[0].message


@pytest.mark.parametrize("method", ["Already settled", "CREDIT NOTE", "Paid", "Refunded"])
def test_state_as_a_way_of_payment_warns(method: str) -> None:
    changed = vary(bank=(method,))

    assert read_fields(changed)["payment_method"] == method
    assert list_warnings(changed) == [MESSAGE]


@pytest.mark.parametrize("method", ["Credit card", "CASH"])
def test_usual_way_of_payment_has_no_warning(method: str) -> None:
    assert not list_warnings(vary(bank=(method,)))


@pytest.mark.parametrize("name", ["buyer_address", "address"])
def test_state_as_a_line_of_an_address_warns(name: str) -> None:
    assert list_warnings(vary(**{name: VOID_ADDRESS})) == [MESSAGE]


def test_state_as_a_name_warns() -> None:
    assert list_warnings(vary(buyer=("VOID",))) == [MESSAGE]


def test_name_with_such_a_word_has_no_warning() -> None:
    assert not list_warnings(vary(buyer=("Final Test Ltd",)))


@pytest.mark.parametrize("quantity", ["1.000", "1,000"])
def test_quantity_of_a_free_item_can_be_ambiguous(quantity: str) -> None:
    assert list_warnings(make_free(quantity)) == [AMBIGUOUS]


@pytest.mark.parametrize("quantity", ["1", "2.5", "1,000.5"])
def test_other_quantity_of_a_free_item_is_clear(quantity: str) -> None:
    assert not list_warnings(make_free(quantity))


def test_quantity_that_the_price_proves_is_clear() -> None:
    numbers = ("1.000", "pcs", "10.00", "10.00", "20%", "2.00", "12.00")

    assert not list_warnings(make_single(numbers, ("20%", "10", "2", "12")))
