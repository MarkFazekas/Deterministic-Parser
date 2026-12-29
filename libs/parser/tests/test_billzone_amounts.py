"""Tests of the numbers of an item of billzone: whether they agree, and whether long ones are still read."""

from dataclasses import replace

import pytest
from billzone import GNOME, change_cell, list_leftovers, list_warnings, make_single, read_fields, vary
from made_billzone import STAKE, Lines, MadeRow

MISTAKE = "amounts_do_not_add_up"
# The VAT is 0.38 from the printed net amount and 0.37 from the exact one, 1.4955.
VATS = (
    ("0.37", "1.87", False),
    ("0.38", "1.88", False),
    ("0.36", "1.86", True),
)
# One more digit each time, until the columns nearly touch.
AMOUNTS = (
    ("10", "2", "12"),
    ("100", "20", "120"),
    ("1,000", "200", "1,200"),
    ("10,000", "2,000", "12,000"),
    ("100,000", "20,000", "120,000"),
    ("1,000,000", "200,000", "1,200,000"),
    ("10,000,000", "2,000,000", "12,000,000"),
    ("100,000,000", "20,000,000", "120,000,000"),
    ("1,000,000,000", "200,000,000", "1,200,000,000"),
    ("10,000,000,000", "2,000,000,000", "12,000,000,000"),
    ("100,000,000,000", "20,000,000,000", "120,000,000,000"),
    ("1,000,000,000,000", "200,000,000,000", "1,200,000,000,000"),
)
NAME = ("Garden gnomes of many sizes and colours for the small yard", "behind the shed")


def test_price_of_many_pieces_is_exact() -> None:
    right = ("1,000", "pcs", "7.00", "7,000.00", "20%", "1,400.00", "8,400.00")
    wrong = ("1,000", "pcs", "7.00", "7,005.00", "20%", "1,401.00", "8,406.00")

    assert not list_warnings(make_single(right, ("20%", "7,000", "1,400", "8,400")))
    assert MISTAKE in list_warnings(make_single(wrong, ("20%", "7,005", "1,401", "8,406")))


@pytest.mark.parametrize("place", [0, 2, 3, 5, 6])
def test_wrong_number_of_an_item_is_a_mistake(place: int) -> None:
    printed = "9" if place == 0 else "777.00"

    assert MISTAKE in list_warnings(change_cell(place, printed))


def test_wrong_rate_of_an_item_is_a_leftover() -> None:
    assert list_leftovers(change_cell(4, "5% (G1)"))


@pytest.mark.parametrize(("vat", "gross", "is_wrong"), VATS)
def test_vat_comes_from_either_net_amount(vat: str, gross: str, *, is_wrong: bool) -> None:
    numbers = ("0.5", "pcs", "2.991", "1.50", "25%", vat, gross)
    changed = make_single(numbers, ("25%", "1.50", vat, gross), "EUR")

    assert (MISTAKE in list_warnings(changed)) == is_wrong


@pytest.mark.parametrize("amounts", AMOUNTS)
def test_long_amounts_beside_a_long_name_are_read(amounts: Lines) -> None:
    net, vat, gross = (f"{amount}.00" for amount in amounts)
    numbers = ("1", "pcs", net, net, "20%", vat, gross)
    row = MadeRow(name=NAME, numbers=numbers)
    invoice = make_single(numbers, ("20%", *amounts))
    changed = replace(invoice, rows=(row,))
    fields = read_fields(changed)
    item = fields["items"][0]

    assert item["name"] == "\n".join(NAME)
    assert item["net"] == net.replace(",", "")
    assert item["gross"] == gross.replace(",", "")
    assert not list_warnings(changed)


def test_long_amounts_move_the_columns_to_the_left() -> None:
    changed = vary(
        rows=(replace(GNOME, name=("Garden gnomes of many sizes and colours for the big yard", "behind it")), STAKE),
        shift=8,
    )

    assert len(read_fields(changed)["items"]) == 2


def test_numbers_that_touch_are_leftovers() -> None:
    numbers = ("1", "pcs", "1,000,000,000,000,000.00", "1,000,000,000,000,000.00", "20%", "1.00", "1.00")

    assert list_leftovers(make_single(numbers, ("20%", "1", "1", "1")))


def test_negative_amounts_are_leftovers() -> None:
    numbers = ("-1", "pcs", "10.00", "-10.00", "20%", "-2.00", "-12.00")

    assert list_leftovers(make_single(numbers, ("20%", "-10", "-2", "-12")))
