"""Tests of the amounts and dates of Invoice / Hotmart."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from hotmart import PLAIN, list_leftovers, list_warnings, read_fields, read_incomplete, vary
from made_course_invoices import AMOUNT_END, TABLE
from made_statements import measure

if TYPE_CHECKING:
    from made_course_invoices import CourseInvoice, ExtraText, MadeItem

LESSON, CLAY = PLAIN.items
SUBTOTAL, TAX, FEE, TOTAL = PLAIN.totals


def with_item(quantity: str, unit_price: str, total: str) -> CourseInvoice:
    item: MadeItem = ("1", ("Pottery lesson",), quantity, unit_price, total)
    return vary(items=(item,))


def make_totals(total: str, zero: str) -> tuple[tuple[str, str], ...]:
    """Makes the totals of an invoice without tax and fee."""
    return (
        ("Subtotal", total),
        ("VAT Total  (0.00%)", zero),
        ("Installment fee", zero),
        ("Amount is paid in full", total),
    )


def with_symbol(symbol: str, amount: str) -> CourseInvoice:
    """Makes an invoice with one item whose amounts have another symbol."""
    _, point, decimals = amount.partition(".")
    zeros = "0" * len(decimals)
    printed = f"{symbol} {amount}"
    item: MadeItem = ("1", ("Clay",), "1", printed, printed)
    totals = make_totals(printed, f"{symbol} 0{point}{zeros}")
    return vary(items=(item,), totals=totals, small=())


def end_at(baseline: float, text: str) -> ExtraText:
    """Places a text whose right edge is that of the amounts."""
    return AMOUNT_END - measure(text, TABLE), baseline, text, TABLE


@pytest.mark.parametrize("printed", ["05/23/2031", "31/02/2031", "3/5/2031", "05.03.2031", "23/05/31", "23 Mai 2031"])
def test_unclear_date_is_a_leftover(printed: str) -> None:
    numbers = (PLAIN.numbers[0], ("Issue Date", printed))

    assert list_leftovers(vary(numbers=numbers)) == [printed]


@pytest.mark.parametrize("printed", ["2031-05-23", "23 May 2031", "23/05/2031"])
def test_formats_of_a_date(printed: str) -> None:
    numbers = (PLAIN.numbers[0], ("Issue Date", printed))

    assert read_fields(vary(numbers=numbers))["issue_date"] == "2031-05-23"


@pytest.mark.parametrize(
    "printed",
    [
        "$ 1.25",
        "No$ 1.25",
        "1.25",
        "USD 1.25",
        "EUR 1,25",
        "EUR 1.257",
        "EUR 1",
        "EUR .25",
        "EUR - 1.25",
        "EUR 1234.50",
        "1.25 EUR",
    ],
)
def test_unclear_amount_is_a_leftover(printed: str) -> None:
    changed = vary(totals=(SUBTOTAL, TAX, ("Installment fee", printed), TOTAL))

    assert printed in list_leftovers(changed)


@pytest.mark.parametrize("printed", ["EUR 110.7", "EUR 1.234", "USD 1", "$ 1.234", "110.70"])
def test_unclear_total_is_a_leftover(printed: str) -> None:
    changed = vary(totals=(SUBTOTAL, TAX, FEE, ("Amount is paid in full", printed)))

    assert printed in list_leftovers(changed)


@pytest.mark.parametrize(
    ("quantity", "unit_price", "total"),
    [
        ("2", "EUR 1.234", "EUR 2,468.00"),
        ("1.500", "EUR 2.00", "EUR 3,000.00"),
        ("1", "EUR 2,00", "EUR 2.00"),
        ("1", "EUR 2.0", "EUR 2.00"),
        ("1", "USD 2.00", "EUR 2.00"),
        ("one", "EUR 2.00", "EUR 2.00"),
        ("1", "EUR 2.00", "2.00"),
        ("", "EUR 2.00", "EUR 2.00"),
        ("1", "", "EUR 2.00"),
        ("1", "EUR 2.00", ""),
    ],
)
def test_unclear_number_of_an_item_is_a_leftover(quantity: str, unit_price: str, total: str) -> None:
    partial = read_incomplete(with_item(quantity, unit_price, total))

    assert "items" not in partial.data


@pytest.mark.parametrize(
    ("quantity", "unit_price", "total"),
    [("2", "EUR 1.234", "EUR 2.47"), ("1.500", "EUR 2.00", "EUR 3.00"), ("3,000", "EUR 0.0125", "EUR 37.50")],
)
def test_three_decimals_that_fit_the_total(quantity: str, unit_price: str, total: str) -> None:
    row = {
        "number": 1,
        "description": "Pottery lesson",
        "quantity": quantity.replace(",", ""),
        "unit_price": unit_price.removeprefix("EUR "),
        "total": total.removeprefix("EUR "),
    }

    assert read_fields(with_item(quantity, unit_price, total))["items"] == [row]


@pytest.mark.parametrize("number", ["1", "3", "", "02"])
def test_item_with_a_wrong_number_is_a_leftover(number: str) -> None:
    clay: MadeItem = (number, *CLAY[1:])

    assert "EUR 19.50" in list_leftovers(vary(items=(LESSON, clay)))


@pytest.mark.parametrize(
    ("symbol", "amount", "currency"),
    [
        ("USD", "64.90", "USD"),
        ("US$", "1,064.90", "USD"),
        ("JPY", "1,064", "JPY"),
        ("KWD", "64.900", "KWD"),
    ],
)
def test_currency(symbol: str, amount: str, currency: str) -> None:
    fields = read_fields(with_symbol(symbol, amount))

    assert (fields["currency"], fields["currency_symbol"]) == (currency, symbol)
    assert fields["total"] == amount.replace(",", "")


@pytest.mark.parametrize("amount", ["64.90", "64"])
def test_symbol_of_several_currencies(amount: str) -> None:
    changed = with_symbol("$", amount)

    assert "currency" not in read_fields(changed)
    assert list_warnings(changed) == ["ambiguous_currency"]


@pytest.mark.parametrize("below", ["5", "0", "123,456,789.00"])
@pytest.mark.parametrize("row", range(4))
def test_number_below_a_total_is_a_leftover(row: int, below: str) -> None:
    baseline = 426.75 + row * 19.5
    # Half a line below the amount.
    extra = end_at(baseline + 9.75, below)

    assert below in " ".join(list_leftovers(vary(extra=(extra,))))


@pytest.mark.parametrize("below", ["0", "5", "."])
@pytest.mark.parametrize("place", ["price", "item", "subtotal", "total"])
def test_text_behind_an_amount_in_euros(place: str, below: str) -> None:
    # The sign of the euro has no width in this file, so a digit seems to stand directly behind the amount.
    printed = "€ 64.90"
    item: MadeItem = ("1", ("Clay",), "1", printed, printed)
    totals = make_totals(printed, "€ 0.00")
    invoice = vary(items=(item,), totals=totals, small=())
    price_end = 403.6 + measure("0 64.90", TABLE) / 2
    end = price_end if place == "price" else AMOUNT_END
    baseline = {"subtotal": 391.5, "total": 450}.get(place, 354.75)
    extra = (end - measure("0", TABLE), baseline, below, TABLE)

    assert read_fields(invoice)["total"] == "64.90"
    leftovers = list_leftovers(replace(invoice, extra=(extra,)))
    assert below in " ".join(leftovers)


# Broken as in the layout: no line has space for the next digit, or for the number behind the currency.
LONG = "CHF\n800,000,000,000,0\n00,888,088.89"
LONG_PRICE = "CHF\n888,888,888,888.8\n88888"
LONG_QUANTITY = "900,000,000\n.000001"
LONG_TOTALS = make_totals(LONG, "CHF 0.00")


def make_long(quantity: str = LONG_QUANTITY, unit_price: str = LONG_PRICE, total: str = LONG) -> CourseInvoice:
    item: MadeItem = ("1", ("Clay",), quantity, unit_price, total)
    return vary(items=(item,), totals=LONG_TOTALS, small=())


def test_numbers_that_are_longer_than_their_columns() -> None:
    fields = read_fields(make_long())
    total = "800000000000000888088.89"

    row = {
        "number": 1,
        "description": "Clay",
        "quantity": "900000000.000001",
        "unit_price": "888888888888.888888",
        "total": total,
    }
    assert (fields["items"], fields["total"]) == ([row], total)


@pytest.mark.parametrize(
    "changed",
    [
        make_long(quantity="900,000,000\n.000002"),
        make_long(quantity="900,000,000"),
        make_long(quantity="900,000\n,000.000001"),
        make_long(unit_price="CHF\n888,888\n,888,888.888888"),
        make_long(unit_price="CHF\n88\n8"),
    ],
    ids=["other digit", "missing line", "space for a digit", "space for a mark", "space beside the currency"],
)
def test_long_numbers_that_are_not_certain(changed: CourseInvoice) -> None:
    assert "items" not in read_incomplete(changed).data


@pytest.mark.parametrize("place", [0, 3])
def test_long_totals_that_do_not_add_up(place: int) -> None:
    totals = list(LONG_TOTALS)
    label, amount = totals[place]
    totals[place] = (label, amount.replace(".89", ".99"))
    changed = replace(make_long(), totals=tuple(totals))

    assert "total" not in read_incomplete(changed).data
