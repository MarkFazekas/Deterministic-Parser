"""Tests of Invoice / TenSoft: the sums, the totals and the currency."""

import pytest
from deterministic_parser.schemas.sums import MISTAKE
from made_tensoft import MadeInvoice, split
from tensoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    with_cells,
    with_total,
)

# As they are printed, and their codes.
CURRENCIES = (("€", "EUR"), ("EUR", "EUR"), ("US$", "USD"))


@pytest.mark.parametrize("cell", ["0|4.00", "0|33.00", "2|1,251.00", "3|3,751.00", "4|5%", "5|75.00", "6|4,501.00"])
def test_wrong_amount(cell: str) -> None:
    """In a known language a wrong sum is a warning. In an unknown one, nothing proves what the columns are."""
    place, amount = split(cell)
    changes = {int(place): amount}
    codes = list_warnings(with_cells(PLAIN, changes))

    assert {MISTAKE, "vat_rates_differ"} & set(codes)
    assert FOREIGN.total_labels[-1] in list_leftovers(with_cells(FOREIGN, changes))


@pytest.mark.parametrize("places", ["35", "36", "56"])
def test_exchanged_amounts(places: str) -> None:
    first, second = map(int, places)
    cells = PLAIN.items[0].cells
    changes = {first: cells[second], second: cells[first]}

    assert MISTAKE in list_warnings(with_cells(PLAIN, changes))
    assert FOREIGN.total_labels[-1] in list_leftovers(with_cells(FOREIGN, changes))


@pytest.mark.parametrize("place", range(4))
def test_unknown_total(place: int) -> None:
    changed = vary(total_labels=change(PLAIN.total_labels, {place: "Late fee:"}))

    assert list_leftovers(changed) == ["Late fee:", PLAIN.totals[place]]


def test_exchanged_totals() -> None:
    net, vat, gross, payable = PLAIN.total_labels

    leftovers = list_leftovers(vary(total_labels=(gross, vat, net, payable)))
    assert leftovers == [gross, "4,580.00", net, "5,371.50"]


def test_unknown_label_of_rate() -> None:
    leftovers = list_leftovers(vary(rate_label="Discount:"))

    assert leftovers.count("Discount:") == 2


@pytest.mark.parametrize("place", range(4))
@BOTH
def test_missing_total(invoice: MadeInvoice, place: int) -> None:
    assert "Round kite" in list_leftovers(with_total(invoice, place, ""))


@pytest.mark.parametrize("place", range(4))
def test_wrong_total(place: int) -> None:
    amount = "7.00 Ft" if place == 3 else "7.00"

    assert MISTAKE in list_warnings(with_total(PLAIN, place, amount))
    assert list_leftovers(with_total(FOREIGN, place, amount))


@BOTH
def test_missing_closing(invoice: MadeInvoice) -> None:
    """Nothing below the items is there, or only a part of it."""
    without_totals = vary(invoice, totals=("",) * 4, note=())

    assert "Round kite" in list_leftovers(vary(without_totals, rates=()))
    assert list_leftovers(without_totals)
    assert list_leftovers(vary(invoice, rates=()))


def test_missing_rate() -> None:
    """One of the rates is not there, or is there twice."""
    first, second = PLAIN.rates

    assert "vat_rates_differ" in list_warnings(vary(rates=(first,)))
    assert "vat_rates_differ" in list_warnings(vary(rates=(first, second, second)))
    assert list_leftovers(vary(FOREIGN, rates=(first,)))


@pytest.mark.parametrize(
    "amount", ["5,371.50", "5,371.50 Paid", "Ft 5,371.50", "5,371.50 Ft 7", "5371.50 Ft", "5,371.50 KWD", "5,372 Ft"]
)
@BOTH
def test_unusual_payable(invoice: MadeInvoice, amount: str) -> None:
    assert amount in list_leftovers(with_total(invoice, 3, amount))


@pytest.mark.parametrize(("symbol", "currency"), CURRENCIES)
@BOTH
def test_currency(invoice: MadeInvoice, symbol: str, currency: str) -> None:
    """The one behind the amount payable holds for all amounts."""
    changed = with_total(invoice, 3, f"5,371.50 {symbol}")
    fields = read_fields(changed)

    assert (fields["currency_symbol"], fields["currency"]) == (symbol, currency)
    assert not list_warnings(changed)


@BOTH
def test_ambiguous_currency(invoice: MadeInvoice) -> None:
    changed = with_total(invoice, 3, "5,371.50 $")

    assert "currency" not in read_fields(changed)
    assert list_warnings(changed) == ["ambiguous_currency"]


@pytest.mark.parametrize("amount", ["4,580.00 €", "4,580.00 EUR", "€ 4,580.00"])
@BOTH
def test_second_currency(invoice: MadeInvoice, amount: str) -> None:
    assert amount in list_leftovers(with_total(invoice, 0, amount))


def test_no_items() -> None:
    """Without an item no amount proves what the others are, so only a known language can be read."""
    totals = ("0.00", "0.00", "0.00", "0.00 Ft")
    known = vary(items=(), rates=(), totals=totals)
    foreign = vary(FOREIGN, items=(), rates=(), totals=totals)

    assert read_fields(known)["total"] == "0.00"
    assert list_warnings(known) == ["part_missing"]
    assert list_leftovers(foreign)
