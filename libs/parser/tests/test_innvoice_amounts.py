"""Tests of Invoice / Innvoice: the items, the VAT rates and the totals."""

import pytest
from deterministic_parser.schemas.sums import MISTAKE
from innvoice import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    group,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    with_cells,
    with_last_item,
    with_one_item,
)
from made_innvoice import MadeInvoice, MadeItem, split


@pytest.mark.parametrize(
    ("place", "cell"),
    [
        *((0, cell) for cell in ("3 pcs", "-3", "3.0", "03", "", "Paid")),
        *((1, cell) for cell in ("", "pcs 5", "5", "pcs: 5")),
        *((2, cell) for cell in ("1 250", "1.250,00", "1250,00", "1 250,00 Ft")),
        *((3, cell) for cell in ("3750", "3 750,00", "3 750 Ft", "-3 750", "3 7 50")),
        *((4, cell) for cell in ("20", "20 % 5", "20 %5", "101 %", "Paid", "20% - MGN")),
        *((6, cell) for cell in ("", "4 500 Paid", "4 500 Ft")),
    ],
)
@BOTH
def test_unusual_cell(invoice: MadeInvoice, place: int, cell: str) -> None:
    assert list_leftovers(with_cells(invoice, {place: cell}))


@pytest.mark.parametrize("cell", ["0|4", "0|33", "2|1 251,00", "3|3 751", "5|75", "6|4 501"])
def test_wrong_amount(cell: str) -> None:
    """In a known language a wrong sum is a warning. In an unknown one, nothing proves what the columns are."""
    place, amount = split(cell)
    changes = {int(place): amount}

    assert MISTAKE in list_warnings(with_cells(PLAIN, changes))
    assert FOREIGN.payable in list_leftovers(with_cells(FOREIGN, changes))


@pytest.mark.parametrize("places", ["35", "36", "56"])
def test_exchanged_amounts(places: str) -> None:
    first, second = map(int, places)
    cells = PLAIN.items[0].cells
    changes = {first: cells[second], second: cells[first]}

    assert MISTAKE in list_warnings(with_cells(PLAIN, changes))
    assert FOREIGN.payable in list_leftovers(with_cells(FOREIGN, changes))


def test_exchanged_headers() -> None:
    net, _, _, gross = PLAIN.header[-4:]
    exchanged = change(PLAIN.header, {4: gross, 7: net})
    unknown = change(PLAIN.header, {3: "Discount"})

    assert "3 750" in list_leftovers(vary(header=exchanged))
    assert "Discount" in list_leftovers(vary(header=unknown))


@pytest.mark.parametrize(
    "amount", ["5 330", "5 330 Paid", "5330 Ft", "5 330,5 Ft", "No$ 5 330", "-5 330 Ft", "5 330 EUR"]
)
@BOTH
def test_unusual_total(invoice: MadeInvoice, amount: str) -> None:
    assert amount in list_leftovers(vary(invoice, amount=amount))


def test_wrong_totals() -> None:
    first, last = PLAIN.rates
    total = change(PLAIN.total, {1: "4 581 Ft"})

    assert MISTAKE in list_warnings(vary(amount="5 331 Ft"))
    assert MISTAKE in list_warnings(vary(total=total))
    for rates in ((first,), (first, last, first)):
        assert "vat_rates_differ" in list_warnings(vary(rates=rates))


@pytest.mark.parametrize("label", ["Deposit", "Paid already"])
def test_unknown_label_of_total(label: str) -> None:
    total = change(PLAIN.total, {0: label})

    assert label in list_leftovers(vary(total=total))
    assert label in list_leftovers(vary(payable=label))


@BOTH
def test_total_in_words(invoice: MadeInvoice) -> None:
    """It is returned as it is printed, also if it says something else, and nothing says that it was checked."""
    other = vary(invoice, words="nine 64/100")

    assert read_fields(other)["total_in_words"] == "nine 64/100"
    assert not list_warnings(other)
    assert list_leftovers(vary(invoice, words="5 330")) == ["5 330"]
    assert list_warnings(vary(invoice, words="paid in full")) == ["unknown_message"]


@pytest.mark.parametrize("digits", range(1, 7))
@BOTH
def test_growing_amounts(invoice: MadeInvoice, digits: int) -> None:
    """The columns come closer to each other with each digit. The program breaks a unit price with more of them."""
    net = "87654321"[:digits]
    amount = group(int(net))
    cells = f"1|pcs|{amount},00|{amount}|0 %|0|{amount}"
    fields = read_fields(with_one_item(invoice, cells))

    assert fields["items"][0]["net"] == net
    assert fields["total"] == net


@BOTH
def test_decimals(invoice: MadeInvoice) -> None:
    printed = with_one_item(invoice, "2,5|pcs|4,40|11,00|5,5 %|0,61|11,61", " EUR")
    fields = read_fields(printed)

    assert (fields["currency"], fields["total"]) == ("EUR", "11.61")
    assert fields["items"][0]["vat_rate"] == "5.5"


@BOTH
def test_ambiguous_currency(invoice: MadeInvoice) -> None:
    printed = with_one_item(invoice, "1|pcs|4,40|4,40|0 %|0,00|4,40", " $")

    assert "ambiguous_currency" in list_warnings(printed)


def test_price_of_zero() -> None:
    """Zero agrees with every quantity, so nothing tells whether "1,000" is one or one thousand."""
    cells = "1,000|pcs|0,00|0|20 %|0|0"

    assert "ambiguous_number" in list_warnings(with_one_item(PLAIN, cells))
    assert FOREIGN.payable in list_leftovers(with_one_item(FOREIGN, cells))


def test_no_items() -> None:
    total = split("Total|0 Ft|0 Ft|0 Ft")
    empty = vary(items=(), rates=(), notes=())
    fields = read_fields(vary(empty, total=total, amount="0 Ft"))

    assert fields["total"] == "0"
    assert not fields["items"]


@BOTH
def test_label_in_item(invoice: MadeInvoice) -> None:
    for text in ("Bank account number: 4", "See Payment due"):
        assert text in list_leftovers(with_last_item(invoice, notes=(text,)))
        assert text in list_leftovers(with_last_item(invoice, names=("Lantern", text)))


@BOTH
def test_line_between_items(invoice: MadeInvoice) -> None:
    """A line without numbers that does not follow another one may be an item too, and then no sum proves anything."""
    first, last = invoice.items
    line = MadeItem(("Lantern without a price",), split("||||||"))
    leftovers = list_leftovers(vary(invoice, items=(first, line, last)))

    assert "Lantern without a price" in leftovers


@pytest.mark.parametrize("count", range(1, 6))
@BOTH
def test_long_texts(invoice: MadeInvoice, count: int) -> None:
    lines = tuple(f"line {number}" for number in "abcdefg"[:count])
    fields = read_fields(with_last_item(invoice, names=lines, notes=lines))
    item = fields["items"][1]

    assert item["name"] == item["note"] == "\n".join(lines)
