"""Tests of what Invoice / Stripe leaves out, because it is not certain what it is."""

from itertools import repeat
from typing import TYPE_CHECKING

import pytest
from made_statements import measure
from made_stripe import LEFT
from stripe import (
    BANK,
    PAYMENTS,
    PLAIN,
    RECEIPT,
    list_leftovers,
    read_fields,
    read_incomplete,
    vary,
    with_extra_total,
    with_item,
    with_number,
    with_total,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from made_stripe import MadeReceipt

MARK = "[1]"
LABELS, PAYMENT = PAYMENTS
UNCLEAR_METHOD = ("Card Fax: 23", "June 1, 2031", "$90.04", "5005-0001")
UNCLEAR_NUMBER = ("Card", "June 1, 2031", "$90.04", "none")
TOTALS_FAILURE = "SchemaError: The totals are not as expected"
HEADER_FAILURE = "SchemaError: The header of the table is not as expected"
FOOTER = PLAIN.footer
BANK_TOP = (BANK.bank_heading, *BANK.bank_text)
HEADLINE = PLAIN.headline


def with_details(*details: tuple[str, str]) -> MadeReceipt:
    return vary(BANK, bank=details)


def with_only_number(number: str) -> MadeReceipt:
    return vary(numbers=(("Invoice number", number),), headline="$90.04 USD due", footer="")


def with_receipt_number(number: str) -> MadeReceipt:
    invoice_number, _, day, method = RECEIPT.numbers
    numbers = (invoice_number, ("Receipt number", number), day, method)
    return vary(RECEIPT, numbers=numbers, footer="")


def with_payment_method(method: str) -> MadeReceipt:
    others = RECEIPT.numbers[:-1]
    return vary(RECEIPT, numbers=(*others, ("Payment method", method)))


def with_payment(payment: tuple[str, ...]) -> MadeReceipt:
    return vary(RECEIPT, payments=(LABELS, payment))


@pytest.mark.parametrize(
    ("receipt", "leftovers"),
    [
        (with_extra_total(5, "Handling", "$5.15"), ["Handling", "$5.15"]),
        (with_extra_total(6, "Applied balance", "-$5.15"), ["Applied balance", "-$5.15"]),
        (with_extra_total(7, "Deposit", "$5.15"), ["Deposit", "$5.15", "Nothing here is real."]),
        (with_total(4, "Late fee"), ["Late fee", "$6.67"]),
        (with_total(4, "Shipping (8% of $83.37)"), ["Shipping (8% of $83.37)", "$6.67"]),
        (with_total(4, "", "$6.67 USD"), ["QQ VAT (8% on $83.37)", "$6.67 USD"]),
        (with_total(4, "", "\N{YEN SIGN}667"), ["QQ VAT (8% on $83.37)", "\N{YEN SIGN}667"]),
        (with_total(1, "WELCOME 10% off"), ["WELCOME 10% off", "-$10.13"]),
        (with_total(1, "WELCOME (free off)"), ["WELCOME (free off)", "-$10.13"]),
        (with_total(1, "", "$10.13"), ["WELCOME (10% off)", "$10.13"]),
        (with_total(1, "", "-$10.130"), ["WELCOME (10% off)", "-$10.130"]),
        (with_total(0, "", "$101"), ["$101"]),
    ],
)
def test_rows_of_the_totals(receipt: MadeReceipt, leftovers: list[str]) -> None:
    assert list_leftovers(receipt) == leftovers


@pytest.mark.parametrize(
    "receipt",
    [
        with_total(5, "Balance"),
        with_total(6, "Balance due"),
        with_total(6, "Amount paid"),
        with_total(6, "", "$90.04 CAD"),
        with_total(6, "", "XQZ 90.04"),
        with_total(1, "", "$-10.13"),
        with_total(1, "", "-$.95"),
        with_total(0, "Subtotal\n5"),
        with_total(4, "QQ VAT (8% on $83.37)\n5"),
        with_extra_total(5, "Total", "$90.04"),
        with_extra_total(5, "Tax exempt", ""),
        with_extra_total(5, "WELCOME (10% off)", "-$10.13"),
        vary(title="Receipt"),
        vary(RECEIPT, title="Invoice"),
    ],
)
def test_totals_that_are_not_certain(receipt: MadeReceipt) -> None:
    assert read_incomplete(receipt).failure == TOTALS_FAILURE


@pytest.mark.parametrize(
    ("receipt", "leftovers"),
    [
        (with_number(1, "Date Of Issue", "May 23, 2031"), ["Date Of Issue", "May 23, 2031"]),
        (with_number(1, "Date of issue", "2031-05-23"), ["2031-05-23"]),
        (with_number(1, "Date of issue", "May 32, 2031"), ["May 32, 2031"]),
        (with_number(1, "Date of issue", "05/06/2031"), ["05/06/2031"]),
        (with_number(1, "Valid until", "May 23, 2031"), ["Date due", "June 6, 2031", HEADLINE, FOOTER]),
        (with_number(2, "Valid until", "June 6, 2031"), [HEADLINE, FOOTER]),
        (with_number(2, "Date due", "June 7, 2031"), [HEADLINE, FOOTER]),
        (with_number(4, "Date paid", "April 1, 2031"), ["Date paid", "April 1, 2031"]),
        (with_number(4, "Course", "One Date due May 5, 2031"), ["Course", "One Date due May 5, 2031"]),
        (with_number(4, "", "5"), ["5"]),
    ],
)
def test_numbers(receipt: MadeReceipt, leftovers: list[str]) -> None:
    assert list_leftovers(receipt) == leftovers


@pytest.mark.parametrize(
    ("receipt", "leftovers"),
    [
        (vary(brand=("Maple      Test",)), ["Maple", "Test"]),
        (vary(seller=("Maple      Paid",), seller_tax_ids=()), ["Maple", "Paid"]),
        (vary(buyer=("Sam      Paid",)), ["Sam", "Paid"]),
        (vary(seller=("Maple", "Ship to"), seller_tax_ids=()), ["Maple", "Ship to"]),
        (vary(seller_tax_ids=("DATE DUE:",)), [*PLAIN.seller, "DATE DUE:"]),
        (vary(buyer=("Sam", "DATE DUE")), ["Sam", "DATE DUE"]),
        (vary(buyer=("Sam", "(Total)")), ["Sam", "(Total)"]),
        (vary(buyer=("Sam", "DATE DUE: 5")), ["Sam", "DATE DUE: 5"]),
        (vary(delivery=("Back door", "Reference")), ["Back door", "Reference"]),
        (vary(delivery_label="Deliver to", buyer=("Sam",)), ["Deliver to", "Sam", "Back door"]),
        (vary(headline="$90.05 USD due June 6, 2031"), ["$90.05 USD due June 6, 2031"]),
        (vary(headline="$90.04 USD paid on June 6, 2031"), ["$90.04 USD paid on June 6, 2031"]),
        (vary(link="Pay now", memo=()), ["Pay now"]),
        (vary(memo=("Bring      it",)), ["Bring", "it"]),
        (vary(footer=f"5{FOOTER}"), [f"5{FOOTER}"]),
        (vary(notes=("Nothing      real",)), ["Nothing", "real"]),
        (vary(notes=("Nothing", "\fMore")), ["Nothing", "More"]),
        (vary(tax_note="A pretend sentence", mark="", notes=()), ["A pretend sentence"]),
        (vary(mark=""), [PLAIN.tax_note]),
        (vary(mark="[2]"), ["[2]", "[2]", PLAIN.tax_note]),
        (vary(tax_note=""), [MARK, MARK]),
        (vary(notice=("The lessons go on.",)), ["The lessons go on."]),
        (vary(RECEIPT, notice=("a      b",)), ["a", "b"]),
    ],
)
def test_texts(receipt: MadeReceipt, leftovers: list[str]) -> None:
    assert list_leftovers(receipt) == leftovers


@pytest.mark.parametrize(
    ("receipt", "leftovers"),
    [
        (with_only_number("MT-501 VAT 77"), ["MT-501 VAT 77"]),
        (with_only_number("none"), ["none"]),
        (with_receipt_number("5005 0001"), ["5005 0001"]),
        (with_receipt_number("unknown"), ["unknown"]),
        (with_payment_method("Card - 0000 Fax: 23"), ["Card - 0000 Fax: 23"]),
        (with_details(("Account holder", "Maple Fax: 23")), ["Maple Fax: 23"]),
        (with_details(("Bank name", "Pretend Bank Phone: 23")), ["Pretend Bank Phone: 23"]),
        (with_details(("Routing number", "501 502")), ["501 502"]),
        (with_details(("Account number", "see")), ["see"]),
        (with_details(("SWIFT code", "TEST 0501")), ["TEST 0501"]),
        (with_details(("Reference", "MT-501 5")), ["MT-501 5"]),
        (with_details(("Reference", "none")), ["none"]),
        (with_payment(UNCLEAR_METHOD), UNCLEAR_METHOD),
        (with_payment(UNCLEAR_NUMBER), UNCLEAR_NUMBER),
    ],
)
def test_numbers_and_codes_have_a_form(receipt: MadeReceipt, leftovers: Sequence[str]) -> None:
    printed = " ".join(list_leftovers(receipt))

    assert all(leftover in printed for leftover in leftovers)


def test_small_print_inside_a_text() -> None:
    # It stands on the line of the memo, between its first two words.
    left = LEFT + measure("Bring", 9) + 0.3
    small_print = (left, 275, "5", 3)

    assert list_leftovers(vary(extra=(small_print,))) == ["Bring5an apron."]


@pytest.mark.parametrize(
    "numbers",
    [
        ("", "$40.00", "0%", "$80.00"),
        ("2", "", "0%", "$80.00"),
        ("2", "$40.00", "", "$80.00"),
        ("2", "$40.00", "0%", ""),
        ("2", "$1.234", "0%", "$2,468.00"),
        ("1.500", "$2.00", "0%", "$3,000.00"),
        ("1.500", "", "0%", "-$3.00"),
        ("1", "$1,23.00", "0%", "$123.00"),
        ("2", "$40.00", "free", "$80.00"),
        ("two", "$40.00", "0%", "$80.00"),
    ],
)
def test_items(numbers: tuple[str, ...]) -> None:
    printed = {"Pottery lesson", *filter(None, numbers)}
    leftovers = list_leftovers(with_item(("Pottery lesson",), *numbers))

    assert set(leftovers) - {MARK} == printed


@pytest.mark.parametrize(
    ("receipt", "leftovers"),
    [
        (with_details(*BANK.bank, ("IBAN", "QQ00")), ["IBAN", "QQ00"]),
        (with_details(*BANK.bank, BANK.bank[0]), ["Account holder", "Maple Test Lessons"]),
        (with_details(("Bank name", "Bank Reference 5")), ["Bank name", "Bank Reference 5"]),
        (with_details(("IBAN", "QQ00")), [*BANK_TOP, "IBAN", "QQ00"]),
        (
            vary(BANK, bank=BANK.bank[:1], bank_text=()),
            [BANK.bank_heading, "Account holder", "Maple Test Lessons"],
        ),
        (with_payment(("Card", "", "$90.04", "5")), ["Card", "$90.04", "5"]),
        (
            with_payment(("Card", "06/01/2031", "$90.04", "5")),
            ["Card", "06/01/2031", "$90.04", "5"],
        ),
        (vary(RECEIPT, payments=(PAYMENT,)), ["Payment history", *PAYMENT]),
    ],
)
def test_details_below_the_totals(receipt: MadeReceipt, leftovers: list[str]) -> None:
    assert list_leftovers(receipt) == leftovers


def test_note_after_a_page_with_room_is_a_leftover() -> None:
    assert "Paid" in list_leftovers(vary(notes=("\fPaid",)))


def test_note_after_a_full_page_is_read() -> None:
    lesson, clay = PLAIN.items
    # So many items fill the page.
    items = (lesson, *repeat(clay, 7))
    full = vary(items=items, notes=("\fPaid",))

    assert read_fields(full)["notes"] == "Paid"


@pytest.mark.parametrize("missing", [0, 1])
def test_footer_that_is_not_on_every_page(missing: int) -> None:
    receipt = vary(tax_note=f"\f{PLAIN.tax_note}", pages_without_footer=(missing,))

    assert list_leftovers(receipt) == [FOOTER]


@pytest.mark.parametrize(
    "header",
    [
        ("Description", "Qty", "List price", "Tax", "Amount"),
        ("Description", "Hours", "Unit price", "Tax", "Amount"),
        ("Description", "Unit price", "Qty", "Tax", "Amount"),
        ("Description", "Qty", "Unit price", "Tax", "Sum"),
        ("Description", "Qty", "(excl. tax)", "Tax", "Amount"),
    ],
)
def test_header(header: tuple[str, ...]) -> None:
    assert read_incomplete(vary(header=header)).failure == HEADER_FAILURE


@pytest.mark.parametrize(
    ("receipt", "failure"),
    [
        (vary(title="Credit note"), "The title is not known"),
        (vary(page_number="Page 1 of 9"), "The number of page 1 is missing"),
        (vary(buyer_label="Ship to", delivery_label=""), "The label of the buyer is missing"),
        (with_total(0, "Net sum"), "The subtotal is missing"),
        (vary(totals=PLAIN.totals[1:]), "The subtotal is missing"),
    ],
)
def test_missing_part(receipt: MadeReceipt, failure: str) -> None:
    assert read_incomplete(receipt).failure == f"SchemaError: {failure}"
