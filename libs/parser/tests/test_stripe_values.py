"""Tests of how Invoice / Stripe understands single texts, and of what it warns about."""

from typing import Any

import pytest
from checks import list_sum_warnings
from made_stripe import NARROW, MadeReceipt
from stripe import (
    BANK,
    PLAIN,
    RECEIPT,
    list_labelled_lines,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
    with_extra_total,
    with_item,
    with_number,
    with_total,
)

Dates = tuple[str | None, str | None]
NO_PERIOD = (None, None)
NUMBERS = ("2", "$40.00", "0%", "$80.00")
NO_RECEIPT_NUMBER = vary(RECEIPT, numbers=RECEIPT.numbers[::2], footer="")
DASH = "\N{EN DASH}"
LONG_NAME = "Maple Test Lessons for Everybody in Placeholder"
LONG_BRAND = ("Maple Test Lessons for", "Everybody in Placeholder", "Town")
LONG_SELLER = vary(seller=(LONG_NAME, "Town"), brand=())
REVERSE_CHARGE = "Tax to be paid on reverse charge basis"
WITH_TAX = (
    ("Subtotal", "$101.30"),
    ("Total excluding tax", "$92.09"),
    ("QQ VAT (10% on $92.09)", "$9.21"),
    ("Total", "$101.30"),
    ("Amount due", "$101.30 USD"),
)


def read_first_item(receipt: MadeReceipt) -> dict[str, Any]:
    fields = read_fields(receipt)
    return dict(fields["items"][0])


def make_simple(amount: str, last_amount: str, price: str) -> MadeReceipt:
    """Makes an invoice with one item in another currency."""
    return vary(
        items=((("Clay",), "2", price, "0%", amount),),
        totals=(("Subtotal", amount), ("Total", amount), ("Amount due", last_amount)),
        headline=f"{last_amount} due June 6, 2031",
        footer="",
    )


@pytest.mark.parametrize(
    ("amount", "last_amount", "price", "currency"),
    [
        ("$8.00", "$8.00 USD", "$4.00", "USD"),
        ("S$8.00", "S$8.00", "S$4.00", "SGD"),
        ("KWD 8.250", "KWD 8.250", "KWD 4.125", "KWD"),
        ("8,000.00Ft", "8,000.00Ft", "4,000.00Ft", "HUF"),
        ("\N{YEN SIGN}8,001", "\N{YEN SIGN}8,001", "\N{YEN SIGN}4,000.5", None),
        ("$8.00", "$8.00", "$4.00", None),
    ],
)
def test_currencies(amount: str, last_amount: str, price: str, currency: str | None) -> None:
    receipt = make_simple(amount, last_amount, price)

    assert read_fields(receipt).get("currency") == currency
    assert ("ambiguous_currency" in list_warnings(receipt)) == (currency is None)


@pytest.mark.parametrize(
    ("lines", "description", "period"),
    [
        (("Lesson", f"Dec 23, 2030{DASH}Jan 23, 2031"), "Lesson", ("2030-12-23", "2031-01-23")),
        (("Lesson", f"May 23 {DASH} May 24, 2031"), "Lesson", ("2031-05-23", "2031-05-24")),
        ((f"May 23{DASH}Jun 23, 2031",), f"May 23{DASH}Jun 23, 2031", NO_PERIOD),
        (("Lesson", f"Jun 23{DASH}May 23, 2031"), f"Lesson\nJun 23{DASH}May 23, 2031", NO_PERIOD),
        (("Lesson", f"Feb 30{DASH}Mar 23, 2031"), f"Lesson\nFeb 30{DASH}Mar 23, 2031", NO_PERIOD),
        (("Lesson", f"May 23{DASH}Jun 23, 2031", "for two"), f"Lesson\nMay 23{DASH}Jun 23, 2031\nfor two", NO_PERIOD),
    ],
)
def test_period_of_an_item(lines: tuple[str, ...], description: str, period: Dates) -> None:
    item = read_first_item(with_item(lines, *NUMBERS))

    assert item["description"] == description
    assert (item.get("period_start"), item.get("period_end")) == period


@pytest.mark.parametrize(
    ("receipt", "name", "expected"),
    [
        (vary(brand=("Oak Shop",)), "brand", "Oak Shop"),
        (vary(brand=("Maple Test", "Lessons")), "seller_name", "Maple Test Lessons"),
        (vary(seller=("Maple", "8 Invented Lane"), brand=()), "seller_name", "Maple"),
        (LONG_SELLER, "seller_name", None),
        (
            vary(LONG_SELLER, brand=LONG_BRAND),
            "seller_name",
            f"{LONG_NAME}\nTown",
        ),
        (vary(LONG_SELLER, design=NARROW), "seller_name", LONG_NAME),
        (vary(memo=("Bring", "", "Clay")), "memo", "Bring\nClay"),
        (vary(notes=("Total $5.15", "Bank name: none")), "notes", "Total $5.15\nBank name: none"),
        (
            with_number(3, "Date due", "ask us"),
            "custom_fields",
            [{"name": "Date due", "text": "ask us"}],
        ),
        (
            with_number(3, "Amount due", "$5.15"),
            "custom_fields",
            [{"name": "Amount due", "text": "$5.15"}],
        ),
        (vary(BANK, notes=(BANK.bank_heading,)), "notes", BANK.bank_heading),
        (vary(BANK, bank=(("Bank name", "Account number Bank"),)), "bank_name", "Account number Bank"),
        (NO_RECEIPT_NUMBER, "receipt_number", None),
    ],
)
def test_data_is_returned_as_printed(receipt: MadeReceipt, name: str, expected: object) -> None:
    assert read_fields(receipt).get(name) == expected


def test_item_without_a_description() -> None:
    assert "description" not in read_first_item(with_item(("",), *NUMBERS))


@pytest.mark.parametrize(
    ("receipt", "field", "expected"),
    [
        (with_item(("Lesson",), "1", "", "0%", "-$80.00"), "amount", "-80.00"),
        (with_item(("Lesson",), "1.500", "$10.00", "0%", "$15.00"), "quantity", "1.500"),
        (with_item(("Lesson",), "3", "$10.555", "0%", "$31.67"), "unit_price", "10.555"),
    ],
    ids=["credit", "three decimals of a quantity", "three decimals of a price"],
)
def test_numbers_of_an_item(receipt: MadeReceipt, field: str, expected: str) -> None:
    assert read_first_item(receipt)[field] == expected


def test_reverse_charge_in_the_totals() -> None:
    fields = read_fields(with_extra_total(5, REVERSE_CHARGE, ""))

    assert {"text": REVERSE_CHARGE} in fields["tax_notes"]


@pytest.mark.parametrize(
    "receipt",
    [
        with_item(("Lesson",), "2", "$40.00", "0%", "$79.00"),
        with_total(4, "QQ VAT (9% on $83.37)"),
        with_total(3, "", "$83.50"),
        with_total(5, "", "$90.05"),
    ],
    ids=["item", "tax", "discounts", "total"],
)
def test_amounts_that_do_not_add_up(receipt: MadeReceipt) -> None:
    assert set(list_warnings(receipt)) == {"amounts_do_not_add_up"}


def test_prices_that_include_the_tax() -> None:
    receipt = vary(totals=WITH_TAX, headline="$101.30 USD due June 6, 2031", footer="")

    assert not list_warnings(receipt)


@pytest.mark.parametrize(
    ("receipt", "lines"),
    [
        (vary(seller=("Maple", "Bill to Oak Road"), seller_tax_ids=()), ["Bill to Oak Road"]),
        (vary(seller=("Maple", "Phone: 5 55"), seller_tax_ids=()), ["Phone: 5 55"]),
        (vary(buyer=("Sam", "DATE DUE as agreed")), ["DATE DUE as agreed"]),
        (vary(buyer=("Sam", "VAT no: QQ 5", "c/o: Kim")), ["VAT no: QQ 5"]),
        (vary(delivery=("Ship to the back", "Hall 7: left")), ["Ship to the back", "Hall 7: left"]),
        (vary(buyer=("Sam", "8 Lane, date due 7")), ["8 Lane, date due 7"]),
        (vary(buyer=("Total Tools Ltd", "8 Lane")), []),
        (vary(seller=("Maple", "Total USD 90.04"), seller_tax_ids=()), ["Total USD 90.04"]),
        (vary(buyer=("Sam", "Date May 3, 2031", "Tax QQ-501")), ["Date May 3, 2031", "Tax QQ-501"]),
        (vary(delivery=("Sam", "Reference QQ-501")), ["Reference QQ-501"]),
        (vary(buyer=("Sam", "Maple Ltd. (Tax number: 5)")), ["Maple Ltd. (Tax number: 5)"]),
        (vary(seller_tax_ids=("Tax ID: QQ000",)), []),
        (vary(seller_tax_ids=("QQ VAT QQ000", "VAT no: QQ 5")), []),
        (vary(seller_tax_ids=("Phone: 5 55",)), ["Phone: 5 55"]),
        (vary(seller_tax_ids=("Total excluding tax: 17",)), ["Total excluding tax: 17"]),
        (vary(seller_tax_ids=("VAT no: QQ 5", "Total 17")), ["Total 17"]),
        (vary(seller_tax_ids=("Date May 3, 2031", "Reference 17")), ["Date May 3, 2031", "Reference 17"]),
        (vary(seller_tax_ids=("Tax: 17",)), ["Tax: 17"]),
        (vary(seller_tax_ids=("Tax ID: QQ000 Phone: 5",)), ["Tax ID: QQ000 Phone: 5"]),
        (vary(seller_tax_ids=("Tax ID: QQ000 Date due 5",)), ["Tax ID: QQ000 Date due 5"]),
        # Without an address, nothing tells the tax number from it.
        (vary(seller=("Maple",), design=NARROW), ["QQ VAT QQ000"]),
        (vary(seller=("Maple", "Hut 12"), seller_tax_ids=(), design=NARROW), []),
    ],
)
def test_labelled_line_in_a_name_or_an_address(receipt: MadeReceipt, lines: list[str]) -> None:
    assert list_labelled_lines(receipt) == lines


@pytest.mark.parametrize(
    ("receipt", "lines"),
    [
        (vary(memo=("Opening hours: 9 to 5", "Date due as agreed")), ["Date due as agreed"]),
        (vary(memo=("AMOUNT DUE: $5.15",)), ["AMOUNT DUE: $5.15"]),
        (vary(notes=("Phone: 5 55", "Bank name: Oak Bank")), ["Bank name: Oak Bank"]),
        (with_number(3, "Date due", "ask us"), ["Date due"]),
        (with_number(3, "Fax", "5 55"), []),
        (with_number(3, "Course", "Pottery Fax: 5"), ["Pottery Fax: 5"]),
    ],
)
def test_known_label_in_a_text_of_the_seller(receipt: MadeReceipt, lines: list[str]) -> None:
    assert list_labelled_lines(receipt) == lines


@pytest.mark.parametrize("place", range(6))
def test_an_unclear_amount_is_no_zero(place: int) -> None:
    _, amount = PLAIN.totals[place]

    assert not list_sum_warnings(read_incomplete(with_total(place, "", f"{amount}7")))


def test_an_unclear_item_is_not_missing_in_the_sum() -> None:
    receipt = with_item(("Lesson",), "2 7", "$40.00", "0%", "$80.00")

    assert not list_sum_warnings(read_incomplete(receipt))


def test_each_wrong_tax_is_named() -> None:
    totals = (
        ("Subtotal", "$101.30"),
        ("Total excluding tax", "$101.30"),
        ("QQ VAT (8% on $101.30)", "$3.00"),
        ("ZZ VAT (2.5% on $101.30)", "$4.00"),
        ("Total", "$108.30"),
        ("Amount due", "$108.30 USD"),
    )
    receipt = vary(totals=totals, headline="$108.30 USD due June 6, 2031", footer="")

    assert list_sum_warnings(read_complete(receipt)) == [
        "8 % of 101.30 is 8.104, but the tax is 3.00.",
        "2.5 % of 101.30 is 2.5325, but the tax is 4.00.",
    ]
