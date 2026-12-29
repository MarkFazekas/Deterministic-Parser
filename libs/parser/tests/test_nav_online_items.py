"""Tests of the items of Invoice / Nav Online, whose amounts have to agree."""

from typing import TYPE_CHECKING

import pytest
from made_online_invoices import MadeItem
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    join_leftovers,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_from,
    with_totals,
)

if TYPE_CHECKING:
    from made_online_invoices import Lines, MadeInvoice

JUG, VASE = PLAIN.items
# Their price is 400 too high.
MANY_JUGS = ("1 000,00", "pcs", "5,00", "20%", "1 080,00", "5 400,00", "6 480,00")
MANY_GROUPS = (("20%", "1 080,00 HUF"), PLAIN.groups[1])
MANY_TOTALS = ("6 230,00 HUF", "1 080,00 HUF", "7 310,00 HUF", "7 310,00 HUF")


def with_cell(invoice: MadeInvoice, place: int, printed: str) -> MadeInvoice:
    jug = JUG._replace(cells=change(JUG.cells, {place: printed}))
    return vary_from(invoice, items=(jug, VASE))


def with_names(names: Lines, details: Lines = ()) -> MadeInvoice:
    return vary(items=(MadeItem(names, JUG.cells, details), VASE))


def swap_amounts(invoice: MadeInvoice, first: int, second: int) -> MadeInvoice:
    """Swaps two amounts of an item, but not the labels above them."""
    amount, other = JUG.cells[first], JUG.cells[second]
    cells = change(JUG.cells, {first: other, second: amount})
    return vary_from(invoice, items=(JUG._replace(cells=cells), VASE))


@pytest.mark.parametrize(
    ("place", "printed"),
    [
        (0, "3"),
        (0, "3,0"),
        (0, "3 00"),
        (0, "3,00 5"),
        (0, "03,00"),
        (0, "1.000"),
        (0, "one"),
        (1, "5"),
        (1, "pcs 5"),
        (2, "1250,00"),
        (2, "1.250,00"),
        (2, "1 250"),
        (2, "1 250,00 HUF"),
        (2, "-"),
        (3, "20"),
        (3, "-20%"),
        (3, "20 %"),
        (3, "20% 5"),
        (3, "v"),
        (4, "750"),
        (4, "750,0"),
        (4, "-0,00"),
        (5, "3 750,000"),
        (6, "4 500,00 5"),
    ],
)
@BOTH
def test_unclear_value_is_a_leftover(invoice: MadeInvoice, place: int, printed: str) -> None:
    assert printed in list_leftovers(with_cell(invoice, place, printed))


@BOTH
@pytest.mark.parametrize("place", range(7))
def test_item_without_a_value_is_a_leftover(invoice: MadeInvoice, place: int) -> None:
    assert "Clay jug" in list_leftovers(with_cell(invoice, place, ""))


@pytest.mark.parametrize("first", [4, 5])
def test_swapped_amounts(first: int) -> None:
    """With known labels a warning names both numbers. With unknown ones, nothing tells which column is which."""
    second = first + 1
    assert "amounts_do_not_add_up" in list_warnings(swap_amounts(PLAIN, first, second))
    assert "3 750,00" in list_leftovers(swap_amounts(FOREIGN, first, second))


def test_swapped_labels_are_leftovers() -> None:
    _, vat, net, _ = PLAIN.header[4:]
    header = change(PLAIN.header, {5: net, 6: vat})

    assert "VAT value" in list_leftovers(vary(header=header))


@pytest.mark.parametrize("place", range(8))
def test_one_unknown_label_leaves_the_items(place: int) -> None:
    header = change(PLAIN.header, {place: ("Words",)})

    assert "Clay jug" in list_leftovers(vary(header=header))


def test_tolerance_does_not_grow_with_the_quantity() -> None:
    jugs = JUG._replace(cells=MANY_JUGS)
    invoice = vary(items=(jugs, VASE), groups=MANY_GROUPS)
    changed = with_totals(invoice, *MANY_TOTALS)
    messages = [warning.message for warning in read_complete(changed).warnings]

    assert messages == ["The unit price of item 1 times its quantity is 5000.00, but its net amount is 5400.00."]


@pytest.mark.parametrize(
    ("place", "printed", "found"),
    [
        (0, "2,00", "The unit price of item 1 times its quantity is 2500.00, but its net amount is 3750.00."),
        (3, "5%", "The VAT rate of item 1 gives 187.50, but its VAT is 750.00."),
        (6, "4 600,00", "The net amount and the VAT of item 1 add up to 4500.00, but its gross amount is 4600.00."),
        (4, "700,00", "The VAT of the items with 20 % adds up to 700.00, but the summary says 750.00."),
    ],
)
def test_item_that_does_not_agree(place: int, printed: str, found: str) -> None:
    warnings = read_complete(with_cell(PLAIN, place, printed)).warnings

    assert found in [warning.message for warning in warnings]


@BOTH
def test_details_with_a_label_are_leftovers(invoice: MadeInvoice) -> None:
    items = (JUG._replace(details=("Clay", "Amount payable: 5")), VASE)

    assert "Amount payable: 5" in list_leftovers(vary_from(invoice, items=items))


def test_details_with_a_serial_number() -> None:
    details = "With words: 5, serial number: 5"

    fields = read_fields(with_names(("Jug",), (details,)))

    assert fields["items"][0]["note"] == details


def test_long_texts_of_an_item() -> None:
    invoice = with_names(("Clay jug with", "a wide rim"), ("One", "Two", "Three"))
    item = read_fields(invoice)["items"][0]

    assert item["name"] == "Clay jug with\na wide rim"
    assert item["note"] == "One\nTwo\nThree"


@pytest.mark.parametrize(
    ("names", "last"),
    [
        (("Clay", "", "jug"), "jug"),
        (("Clay          jug",), "jug"),
        (("Clay", "jug that is much wider than its column can be"), "jug that is much wider than its column can be"),
    ],
)
def test_unclear_name_is_a_leftover(names: Lines, last: str) -> None:
    assert last in join_leftovers(with_names(names))


def test_empty_line_in_the_details_is_not_cut_silently() -> None:
    assert "Two" in list_leftovers(with_names(("Clay",), ("One", "", "Two")))


@BOTH
def test_large_quantity_and_exact_price(invoice: MadeInvoice) -> None:
    amounts = JUG.cells[3:]
    jug = JUG._replace(cells=("1 000 000,00", "kilometres", "0,00375", *amounts))
    fields = read_fields(vary_from(invoice, items=(jug, VASE)))
    item = fields["items"][0]

    assert item["quantity"] == "1000000.00"
    assert item["unit_price"] == "0.00375"


def test_currency_without_decimals() -> None:
    cells = ("3,00", "pcs", "12,5", "20%", "8", "38", "46")
    changed = vary(items=(MadeItem(("Cup",), cells),), currency="Currency: JPY")
    changed = vary_from(changed, groups=(("20%", "8 JPY"),))
    invoice = with_totals(changed, "38 JPY", "8 JPY", "46 JPY", "46 JPY")

    assert read_fields(invoice)["total"] == "46"
    assert not list_warnings(invoice)


def make_free(invoice: MadeInvoice) -> MadeInvoice:
    """Makes all amounts zero, so that every sum agrees."""
    free = dict.fromkeys((2, 4, 5, 6), "0,00")
    jug, vase = invoice.items
    jugs = jug._replace(cells=change(jug.cells, free))
    vases = vase._replace(cells=change(vase.cells, free))
    zero = "0,00 HUF"
    groups = (("20%", zero), ("MGN", zero, "Margin scheme"))
    changed = vary_from(invoice, items=(jugs, vases), groups=groups)
    return with_totals(changed, zero, zero, zero, zero)


def test_product_of_zero_proves_nothing() -> None:
    # In an unknown language, only the amounts tell the columns apart.
    assert not list_warnings(make_free(PLAIN))
    assert "3,00" in list_leftovers(make_free(FOREIGN))
