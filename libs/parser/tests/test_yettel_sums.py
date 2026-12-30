"""Tests of Invoice / Yettel: the amounts and the VAT summary."""

from decimal import Decimal
from itertools import chain, product, repeat
from typing import TYPE_CHECKING

import pytest
from made_yettel_amounts import FOG_HORN, SIGNAL, TIDE_CHART, Amounts, MadeGroup, MadePhone
from yettel import (
    BOTH,
    PLAIN,
    edit,
    is_silent,
    list_items,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
    with_items,
    with_one_item,
)

if TYPE_CHECKING:
    from made_yettel_pages import MadeBill

MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"
AMOUNTS = (
    ("net_total", "3327.25"),
    ("vat_total", "642.45"),
    ("gross_total", "3969.70"),
    ("payable_net", "3327.00"),
    ("payable_vat", "642.00"),
    ("total", "3969.00"),
    ("currency", "HUF"),
    ("currency_symbol", "Ft"),
    ("remaining_balance", "270.00"),
    ("current_balance", "3969.00"),
    ("closing_balance", "4239.00"),
)
# The pages behind the first one, and a height on them.
SECOND_PAGE = product((2,), range(170, 790, 60))
THIRD_PAGE = product((3,), range(170, 370, 25))
PLACES = tuple(chain(SECOND_PAGE, THIRD_PAGE))


def test_amounts() -> None:
    fields = read_fields(PLAIN)
    phones = fields["phone_numbers"]

    printed = [(name, fields[name]) for name, _ in AMOUNTS]
    assert tuple(printed) == AMOUNTS
    assert [phone["payable"] for phone in phones] == ["3384.94", "584.76"]


@BOTH
def test_currency_without_rounding(bill: MadeBill) -> None:
    euros = vary(bill, symbol="\u20ac")
    fields = read_fields(euros)

    assert (fields["total"], fields["currency"]) == ("3969.70", "EUR")
    assert not list_warnings(euros)


@pytest.mark.parametrize("symbol", ["JPY", "Fr", "Paid"])
def test_currency_that_does_not_fit(symbol: str) -> None:
    """One has no decimals, and nobody knows the others."""
    assert not is_silent(vary(PLAIN, symbol=symbol))


@pytest.mark.parametrize(
    "amount", ["3969,00 Ft", "3 969 Ft", "3 969,0 Ft", "3.969,00 Ft", "-3 969,00 Ft 7", "3 969,00 \u20ac"]
)
@BOTH
def test_large_amount_in_another_form(bill: MadeBill, amount: str) -> None:
    assert read_incomplete(edit(bill, "3 969,00 Ft", amount)).failure


@pytest.mark.parametrize(
    ("old", "new", "place"),
    [
        ("3 969,00", "3 968,00", 0),
        ("3 327,25", "3 328,25", 1),
        ("3 327,25", "3327,25", 1),
        ("3327,25", "3 327,25", 2),
        ("3327,25", "3327,26", 2),
        ("3384,94", "3384,95", 3),
        ("544,99", "545,99", 2),
        ("0,00", "7,00", 0),
    ],
)
@BOTH
def test_repeated_amount_that_differs(bill: MadeBill, old: str, new: str, place: int) -> None:
    """Nobody knows which of the two amounts is right."""
    assert read_incomplete(edit(bill, old, new, place)).failure


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("615,75", "615,76", ROUNDING),
        ("615,75", "616,75", MISTAKE),
        ("2,00", "3,00", MISTAKE),
        ("07/28", "08/28", MISTAKE),
        ("487,30", "487,40", MISTAKE),
        ("2839,95", "2840,95", MISTAKE),
        ("3 327,00", "3 326,00", MISTAKE),
        ("642,00", "643,00", MISTAKE),
        ("270,00", "280,00", MISTAKE),
        ("3969,00", "3979,00", MISTAKE),
        ("4239,00", "4238,00", MISTAKE),
        ("-3000,00", "-2000,00", MISTAKE),
        ("3270,00", "3370,00", MISTAKE),
        ("CPA 00.41.25", "CPA 00.41.10", MISTAKE),
        ("627,11", "627,21", MISTAKE),
    ],
)
@BOTH
def test_amount_that_does_not_fit(bill: MadeBill, old: str, new: str, code: str) -> None:
    assert code in list_warnings(edit(bill, old, new, 0))


def test_vat_rounded_for_each_phone_number() -> None:
    """Each number has 0.004 less than its VAT, so the VAT of the whole base is 0.01 more than the sum."""
    item = FOG_HORN._replace(price="0,52")
    numbers = ("00-000-0731", "00-000-0732", "00-000-0733")
    groups = (MadeGroup("Every month", (item,)),)
    phones = [MadePhone(number, groups) for number in numbers]
    bill = vary(PLAIN, phones=tuple(phones))
    rate = read_fields(bill)["vat_rates"][0]

    assert (rate["net"], rate["vat"]) == ("1.56", "0.30")
    assert not list_warnings(bill)
    wrong = edit(bill, "0,30", "0,32", 3)
    assert set(list_warnings(wrong)) == {MISTAKE}


def test_part_of_a_month_with_endless_decimals() -> None:
    """The gross price is exactly 789.90, and the cut must not make 789.89 of it."""
    item = SIGNAL._replace(quantity="08/28", price="2633,00", rate="5", period="02.04. - 02.11.")
    bill = with_items(PLAIN, item)

    assert list_items(bill)[0]["gross"] == "789.90"
    assert not list_warnings(bill)


ADVANCE = Amounts(Decimal("-700.00"), Decimal("-140.00"), Decimal("-840.00"))
LEFT = Amounts(Decimal("73.15"), Decimal("14.63"), Decimal("87.78"))
PHONE = PLAIN.phones[0]._replace(advance=ADVANCE, left=LEFT)
WITH_ADVANCE = vary(PLAIN, phones=(PHONE,))


def test_advance_that_is_left() -> None:
    advance = read_fields(WITH_ADVANCE)["phone_numbers"][0]["advance_left"]

    assert advance == [{"description": "Advance left (20% VAT)", "net": "73.15", "vat": "14.63", "gross": "87.78"}]
    assert not list_warnings(WITH_ADVANCE)


@pytest.mark.parametrize(
    ("old", "new", "codes"),
    [
        ("73,15", "74,15", {MISTAKE}),
        ("14,63", "15,63", {MISTAKE}),
        ("87,78", "88,78", {MISTAKE}),
        ("Advance left (20% VAT)", "Advance left (8% VAT)", {MISTAKE}),
    ],
)
def test_advance_that_does_not_fit(old: str, new: str, codes: set[str]) -> None:
    assert set(list_warnings(edit(WITH_ADVANCE, old, new))) == codes


def test_advance_without_a_rate() -> None:
    assert read_incomplete(edit(WITH_ADVANCE, "Advance left (20% VAT)", "Advance left (VAT)")).failure


@pytest.mark.parametrize("quantity", ["2", "100", "1000"])
def test_tolerance_does_not_grow(quantity: str) -> None:
    """Two cents are a mistake, however many pieces there are."""
    bill = edit(with_one_item(PLAIN, quantity=quantity), "50,00", "50,02", 0)

    assert set(list_warnings(bill)) == {MISTAKE}


def test_vat_of_many_items() -> None:
    """The VAT of each item is cut off, and that of their sum is rounded. The items prove the second one."""
    cheap = TIDE_CHART._replace(quantity="1", price="0,99")
    items = tuple(repeat(cheap, 12))
    bill = with_items(PLAIN, *items)
    phone = read_fields(bill)["phone_numbers"][0]

    assert (phone["items_vat"], phone["telecom_vat"]) == ("0.84", "0.95")
    assert not list_warnings(bill)
    # The same amounts are printed in the summary, so a wrong one is a mistake in any case.
    assert not is_silent(edit(bill, "0,84", "0,94"))
    assert not is_silent(edit(bill, "0,95", "0,85"))


@pytest.mark.parametrize(
    "label", ["Balance of this invoice", "Closing balance", "Remaining balance", "VAT summary", "Total"]
)
def test_label_of_an_amount(label: str) -> None:
    """Another wording at the place of an amount can mean another amount."""
    assert "Late fee" in list_leftovers(edit(PLAIN, label, "Late fee"))


@pytest.mark.parametrize(("page", "top"), PLACES)
@BOTH
def test_missing_end_of_page(bill: MadeBill, page: int, top: int) -> None:
    """The page number is right, but everything between a height and the bottom is missing."""
    assert not is_silent(vary(bill, missing=(page, top, 810)))


@pytest.mark.parametrize("top", [255, 280, 305, 320, 335, 360, 380])
@BOTH
def test_missing_end_of_first_page(bill: MadeBill, top: int) -> None:
    assert not is_silent(vary(bill, missing=(1, top, 520)))


@pytest.mark.parametrize(("page", "top"), PLACES)
@BOTH
def test_missing_part_of_page(bill: MadeBill, page: int, top: int) -> None:
    """Some lines are missing, and all below them is there."""
    part = (page, top, top + 30)

    assert not is_silent(vary(bill, missing=part))


@BOTH
def test_no_fees(bill: MadeBill) -> None:
    """Without a phone number there are no summaries either."""
    empty = vary(bill, phones=())
    fields = read_fields(empty)

    assert fields["phone_numbers"] == fields["vat_rates"] == []
    assert fields["total"] == "0.00"
    assert not list_warnings(empty)


def test_fees_without_phone_numbers() -> None:
    bill = edit(vary(PLAIN, phones=()), "0,00 Ft", "70,00 Ft")

    assert not is_silent(edit(bill, "0,00", "70,00"))
