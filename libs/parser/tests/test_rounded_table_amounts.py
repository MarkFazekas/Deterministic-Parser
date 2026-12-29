"""Checks the amounts of Invoice / Rounded Table, which have the same sign between thousands and before decimals."""

from dataclasses import replace

import pytest
from made_rounded_tables import MadeItem
from rounded_table import is_left, list_warnings, read_complete, read_fields, sell, sell_many, vary, vary_total

QUANTITIES = (("1.125", "€9.00"), ("32.5", "€260.00"), ("1500", "€12.000.00"))
ROUNDED_TOTALS = (("€11.35", True), ("€11.34", True), ("€11.38", False))
MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"
NEGATIVE = (("Total excl. VAT", "€-8.00"), ("VAT 0%", "€0"), ("Total incl. VAT", "€-8.00"))


@pytest.mark.parametrize(
    ("amount", "zero", "expected"),
    [
        ("€6.30", "€0", "6.30"),
        ("€6.300.00", "€0", "6300.00"),
        ("€1.006.300.00", "€0", "1006300.00"),
        ("KWD 6.300", "KWD 0", "6.300"),
        ("KWD 1.006.300", "KWD 0", "1006.300"),
        ("JPY 6.300", "JPY 0", "6300"),
    ],
)
def test_the_currency_tells_what_a_point_means(amount: str, zero: str, expected: str) -> None:
    invoice = sell(amount, zero=zero)

    assert not list_warnings(invoice)
    assert read_fields(invoice)["total"] == expected


@pytest.mark.parametrize(
    ("amount", "zero", "warnings"),
    [
        ("$6.300", "$0", ["ambiguous_currency", "whole_amounts"]),
        ("£6.300", "£0", ["ambiguous_currency", "whole_amounts"]),
        ("¥6.300", "¥0", ["ambiguous_currency", "whole_amounts"]),
        ("HUF 6.300", "HUF 0", ["whole_amounts"]),
        ("$630", "$0", ["ambiguous_currency"]),
    ],
)
def test_doubtful_whole_amounts_are_reported(amount: str, zero: str, warnings: list[str]) -> None:
    invoice = sell(amount, zero=zero)

    assert list_warnings(invoice) == warnings
    assert read_fields(invoice)["total"] in {"6300", "630"}


@pytest.mark.parametrize(
    ("amount", "zero"),
    [
        ("€6.300", "€0"),
        ("€630", "€0"),
        ("IQD 6.300", "IQD 0"),
        ("CHF 6.300", "CHF 0"),
        ("€.30", "€0"),
        ("€6,30", "€0"),
        ("€06.30", "€0"),
        ("€6300.40", "€0"),
        ("€6.30.40", "€0"),
        ("-€6.30", "€0"),
        ("No€ 6.30", "€0"),
        ("KWD6.300", "KWD 0"),
        ("$6.30", "€0"),
    ],
)
def test_an_unclear_amount_is_left(amount: str, zero: str) -> None:
    assert is_left(amount, sell(amount, zero=zero))


@pytest.mark.parametrize(("quantity", "total"), QUANTITIES)
def test_a_quantity_can_have_decimals(quantity: str, total: str) -> None:
    items = read_fields(sell("€8.00", quantity=quantity, total=total))["items"]

    assert items[0]["quantity"] == quantity


@pytest.mark.parametrize(
    ("quantity", "price", "total"),
    [
        ("1.000", "€8.00", "€8.00"),
        ("1.125", "€8.00", "€9.000.00"),
        ("1.125", "€0", "€0"),
        ("1 7", "€8.00", "€8.00"),
        ("-1", "€8.00", "€8.00"),
    ],
)
def test_an_unclear_quantity_is_left(quantity: str, price: str, total: str) -> None:
    assert is_left(quantity, sell(price, quantity=quantity, total=total))


def test_a_row_without_an_amount_is_left() -> None:
    assert is_left("Test Lantern", vary(items=(MadeItem(tax=""),)))


@pytest.mark.parametrize("part", ["quantity", "price", "tax", "total"])
def test_a_number_below_a_number_is_left(part: str) -> None:
    printed = getattr(MadeItem(), part)
    item = replace(MadeItem(), **{part: f"{printed}\n7"})

    assert is_left("7", vary(items=(item,)))


@pytest.mark.parametrize("part", ["price", "total"])
def test_an_amount_with_enough_space_is_not_joined(part: str) -> None:
    whole = MadeItem(price="€-8.00", tax="€0", total="€-8.00")
    item = replace(whole, **{part: "€-\n8.00"})

    assert is_left("8.00", vary(items=(item,), totals=NEGATIVE))


def test_an_amount_that_did_not_fit_is_joined() -> None:
    invoice = vary(
        title="Credit invoice",
        details=("Credit invoice for: T-6990",),
        edges=(48, 380.1, 415.9, 468.3, 547.4),
        items=(MadeItem(price="€-\n100.00", tax="€-20.00", total="€-\n120.00"),),
        totals=(("Total excl. VAT", "€-100.00"), ("VAT 20%", "€-20.00"), ("Total incl. VAT", "€-120.00")),
    )

    assert not list_warnings(invoice)
    assert read_fields(invoice)["items"][0]["total"] == "-120.00"


def test_a_number_behind_an_amount_is_left() -> None:
    assert is_left("€1.452.00 7", vary_total(2, "Total incl. VAT", "€1.452.00 7"))
    assert is_left("€1.452.007", vary_total(2, "Total incl. VAT", "€1.452.007"))


def test_a_printed_contradiction_changes_nothing() -> None:
    invoice = vary_total(2, "Total incl. VAT", "€1.453.00")
    answer = read_complete(invoice)

    assert read_fields(invoice)["total"] == "1453.00"
    assert [warning.code for warning in answer.warnings] == [MISTAKE, MISTAKE]
    assert answer.warnings[0].message == (
        "The totals of the items add up to 1452.00, but the total including VAT is 1453.00."
    )


@pytest.mark.parametrize(
    ("item", "codes"),
    [
        (MadeItem(), []),
        # The price can be rounded, but a single row has nothing else that is added up.
        (MadeItem(price="€10.01"), [ROUNDING]),
        (MadeItem(total="€12.01"), [ROUNDING, MISTAKE]),
        (MadeItem(price="€11.00"), [MISTAKE, MISTAKE]),
        (MadeItem(tax="€2.50", total="€12.50"), [MISTAKE, MISTAKE, MISTAKE]),
    ],
)
def test_a_wrong_row_is_reported(item: MadeItem, codes: list[str]) -> None:
    totals = (("Total excl. VAT", "€10.00"), ("VAT 20%", "€2.00"), ("Total incl. VAT", "€12.00"))

    assert list_warnings(vary(items=(item,), totals=totals)) == codes


@pytest.mark.parametrize(
    ("with_tax", "codes"),
    [
        ("€40.00", []),
        ("€40.01", [ROUNDING, ROUNDING]),
        ("€39.99", [ROUNDING, ROUNDING]),
        ("€40.02", [MISTAKE, MISTAKE]),
        ("€26.67", [MISTAKE, MISTAKE]),
    ],
)
def test_rounding_explains_only_half_a_cent_a_row(with_tax: str, codes: list[str]) -> None:
    row = MadeItem(price="€13.33", tax="€0", total="€13.33")
    first = replace(row, price="€13.34", total="€13.34")
    totals = (("Total excl. VAT", "€40.00"), ("VAT 0%", "€0"), ("Total incl. VAT", with_tax))

    items = (first, row, row)
    assert list_warnings(vary(items=items, totals=totals)) == codes


@pytest.mark.parametrize("count", [1, 3, 4])
def test_a_lost_or_doubled_row_is_a_mistake(count: int) -> None:
    items = sell_many(count).items
    invoice = replace(sell_many(2), items=items)

    assert MISTAKE in list_warnings(invoice)


def test_the_vat_can_be_the_sum_of_rounded_rows() -> None:
    row = MadeItem(price="€0.03", tax="€0.01", total="€0.04")
    totals = (("Total excl. VAT", "€0.12"), ("VAT 20%", "€0.04"), ("Total incl. VAT", "€0.16"))

    invoice = vary(items=(row, row, row, row), totals=totals)

    assert list_warnings(invoice) == [ROUNDING]


@pytest.mark.parametrize(("total", "is_read"), ROUNDED_TOTALS)
def test_a_rounded_row_proves_its_quantity(total: str, *, is_read: bool) -> None:
    item = MadeItem(quantity="1.125", price="€8.41", tax="€1.89", total=total)
    totals = (("Total excl. VAT", "€9.46"), ("VAT 20%", "€1.89"), ("Total incl. VAT", total))
    invoice = vary(items=(item,), totals=totals)

    if is_read:
        assert read_fields(invoice)["items"][0]["quantity"] == "1.125"
    else:
        assert is_left("1.125", invoice)


def test_a_document_without_items_is_read() -> None:
    totals = (("Total excl. VAT", "€0"), ("VAT 0%", "€0"), ("Total incl. VAT", "€0"))

    assert not list_warnings(vary(items=(), totals=totals))
