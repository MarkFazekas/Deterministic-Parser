"""Tests of Invoice / TenSoft: the table of the items."""

import pytest
from made_tensoft import BOLD, LEFT, UNIT, MadeInvoice, MadeItem, split
from tensoft import (
    BOTH,
    PLAIN,
    change,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    with_cells,
    with_identifier,
    with_item,
    with_many_items,
    with_more_items,
    with_one_item,
)


def test_items() -> None:
    first, second = read_fields(PLAIN)["items"]

    assert first == {
        "name": "Round kite",
        "identifier": "K-81",
        "quantity": "3.00",
        "unit": "pcs",
        "unit_price": "1250.00",
        "net": "3750.00",
        "vat_rate": "20",
        "vat": "750.00",
        "gross": "4500.00",
    }
    assert "identifier" not in second


@pytest.mark.parametrize(
    ("place", "cells"),
    [
        (0, "3|-3.00|03.00|3,00||Paid|3.00 7"),
        (1, "pcs 5|5|pcs: 5"),
        (2, "1250.00|1 250.00|1,250|1.250,00|1,250.00 Ft|"),
        (3, "3750.00|3,750|3,750.00 Ft|-3,750.00|3,750.000|"),
        (4, "20|20 %|20% 5|120%|Paid|EX|"),
        (6, "|4,500.00 Paid|4,500.00 €|4,500.0"),
    ],
)
@BOTH
def test_unusual_cell(invoice: MadeInvoice, place: int, cells: str) -> None:
    for cell in split(cells):
        assert list_leftovers(with_cells(invoice, {place: cell})), cell


@pytest.mark.parametrize("place", range(8))
def test_unknown_column(place: int) -> None:
    """If the other labels are known, an unknown one means something else, and no item is read."""
    header = change(PLAIN.header, {place: "Deposit"})
    leftovers = list_leftovers(vary(header=header))

    assert any("Deposit" in text for text in leftovers)
    assert "Round kite" in leftovers


def test_exchanged_columns() -> None:
    net, gross = PLAIN.header[4], PLAIN.header[7]
    header = change(PLAIN.header, {4: gross, 7: net})

    assert "Round kite" in list_leftovers(vary(header=header))


def test_net_amount_and_rate() -> None:
    """They look like one text, and only the edges of both tell them apart."""
    large = with_one_item(PLAIN, "1.00|pcs|987,654,321.00|987,654,321.00|20%|197,530,864.20|1,185,185,185.20")
    touching = with_cells(PLAIN, {3: "3,750.00", 4: ""})
    joined = with_cells(PLAIN, {3: "3,750.00 20%", 4: ""})

    assert read_fields(large)["items"][0]["net"] == "987654321.00"
    assert "3,750.00" in list_leftovers(touching)
    assert "3,750.00 20%" in list_leftovers(joined)


@pytest.mark.parametrize("digits", range(1, 10))
@BOTH
def test_growing_amount(invoice: MadeInvoice, digits: int) -> None:
    net = 5 * 10 ** (digits - 1)
    tax = net // 5
    amounts = (net, tax, net + tax)
    price, vat, gross = (f"{amount:,}.00" for amount in amounts)
    cells = f"1.00|pcs|{price}|{price}|20%|{vat}|{gross}"
    fields = read_fields(with_one_item(invoice, cells))

    assert fields["net_total"] == f"{net}.00"
    assert fields["items"][0]["vat_rate"] == "20"


@BOTH
def test_numbers_with_more_decimals(invoice: MadeInvoice) -> None:
    fields = read_fields(with_one_item(invoice, "2.7183|m2|3.07146|8.35|5.5%|0.46|8.81", " €"))

    item = fields["items"][0]
    assert item["unit_price"] == "3.07146"
    assert item["vat_rate"] == "5.5"
    assert fields["currency"] == "EUR"


@BOTH
def test_item_without_unit(invoice: MadeInvoice) -> None:
    fields = read_fields(with_cells(invoice, {1: ""}))

    assert "unit" not in fields["items"][0]


@BOTH
def test_long_texts(invoice: MadeInvoice) -> None:
    names = ("Restoration of a very large old round kite with all of its strings,", "with new paper and a tail")
    parts = (f"{'KITE-0081-' * 5}KITE-", "0081-81")
    changed = with_cells(with_identifier(invoice, *parts), {1: "running metres"})
    fields = read_fields(with_item(changed, names=names, more_units=("of string",)))
    first = fields["items"][0]

    assert first["name"] == "\n".join(names)
    assert first["identifier"] == "".join(parts)
    assert first["unit"] == "running metres\nof string"


@pytest.mark.parametrize("line", ["PAID", "Discount", "Old kite"])
@BOTH
def test_text_below_short_name(invoice: MadeInvoice, line: str) -> None:
    """The first line had room for it, so it is another text, such as an item without numbers."""
    assert line in list_leftovers(with_item(invoice, names=("Round kite", line)))


@BOTH
def test_text_below_short_unit(invoice: MadeInvoice) -> None:
    assert "Paid" in list_leftovers(with_item(invoice, more_units=("Paid",)))


@pytest.mark.parametrize("part", ["Paid", "K-81 Paid", "K-81 7", "2031.05.08", ""])
@BOTH
def test_unusual_identifier(invoice: MadeInvoice, part: str) -> None:
    changed = with_identifier(invoice, part)

    assert list_leftovers(changed) == list(changed.items[0].identifier)


def test_unknown_label_of_identifier() -> None:
    assert list_leftovers(with_item(PLAIN, identifier=("Discount: 5",))) == ["Discount: 5"]


@BOTH
def test_state_in_name_of_an_item(invoice: MadeInvoice) -> None:
    """Only a clear word counts, because an item can be a deposit."""
    assert list_warnings(with_item(invoice, names=("Cancelled",))) == ["unknown_message"]


@pytest.mark.parametrize("name", ["Paid parking", "Deposit", "Order number: 17", "Payable: 5.00", "Total 7"])
@BOTH
def test_any_name_of_an_item(invoice: MadeInvoice, name: str) -> None:
    """An item can be anything, so an ordinary word in its name causes no warning."""
    changed = with_item(invoice, names=(name,))

    assert read_fields(changed)["items"][0]["name"] == name
    assert not list_warnings(changed)


@pytest.mark.parametrize("name", ["", "Round kite"])
@BOTH
def test_item_without_a_part(invoice: MadeInvoice, name: str) -> None:
    """An item always has a name and numbers."""
    cells = ("",) * 7 if name else invoice.items[0].cells

    assert list_leftovers(with_more_items(invoice, MadeItem((name,), cells)))


@pytest.mark.parametrize("quantity", ["1.000", "7.000"])
@BOTH
def test_price_of_zero(invoice: MadeInvoice, quantity: str) -> None:
    free = MadeItem(("Free kite",), split(f"{quantity}|pcs|0.00|0.00|20%|0.00|0.00"))
    changed = with_more_items(invoice, free)

    assert list_warnings(changed) == ["ambiguous_number"]


@pytest.mark.parametrize("left", [LEFT, UNIT, 246.6, 400, 520])
@pytest.mark.parametrize("line", range(4))
@BOTH
def test_text_between_rows(invoice: MadeInvoice, left: float, line: int) -> None:
    """Half a line below each line of the items, and beside the header."""
    stray = (1, left, 263 + line * 9.92, "Paid 7", BOLD)

    assert list_leftovers(vary(with_many_items(invoice, 3), extra=(stray,)))
