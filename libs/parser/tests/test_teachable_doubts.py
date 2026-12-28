"""Tests that Invoice / Teachable leaves out what is not certain, instead of returning a wrong value."""

import pytest
from made_receipts import PAGE_BREAK, USUAL, ExtraText, MadeReceipt, Row
from teachable import PLAIN, list_leftovers, vary

PRODUCT, DISCOUNT, SUBTOTAL, TAX = PLAIN.rows
NUMBER, PURCHASED, ISSUED = PLAIN.order
BROKEN_NAME = ("Glazing at Home with a Very Patient", PAGE_BREAK, "Teacher")
_, *PROVIDER = PLAIN.provider
_, *SUPPLIER = PLAIN.supplier
_, *PAYMENT = PLAIN.payment


def replace_label(place: int, wording: str) -> MadeReceipt:
    """Gives one row another label."""
    rows = list(PLAIN.rows)
    rows[place] = ((wording,), rows[place][1])
    return vary(rows=tuple(rows))


def replace_amount(place: int, amount: str) -> MadeReceipt:
    rows = list(PLAIN.rows)
    rows[place] = (rows[place][0], amount)
    return vary(rows=tuple(rows))


@pytest.mark.parametrize(
    ("changed", "leftover"),
    [
        (vary(heading=("Credit note for Glazing at Home",)), "Credit note for Glazing at Home"),
        (vary(heading=("Refund for Glazing at Home",)), "Refund for Glazing at Home"),
        (vary(heading=("Thanks for purchasing Kiln",)), "Thanks for purchasing Kiln"),
        (vary(contact=("Teacher", *PLAIN.contact[1:])), "Teacher"),
        (vary(addresses=("Shipped to", "Fictional Mill Ltd")), "Shipped to"),
        (vary(addresses=("Billing Info", "1 Road", "", "Pickup Address")), "Pickup Address"),
        (vary(order=("Refund Number: 70042", PURCHASED, ISSUED)), "Refund Number: 70042"),
        (vary(order=(NUMBER, PURCHASED, "Due Date: 07 Apr 2031")), "Due Date: 07 Apr 2031"),
        (vary(order=(NUMBER, ISSUED, PURCHASED)), PURCHASED),
        (vary(payment=("Refund Method", *PAYMENT)), "Refund Method"),
        (replace_label(1, "Deposit"), "Deposit"),
        (replace_label(2, "Net"), "Net"),
        (replace_label(3, "Late fee"), "Late fee"),
        (vary(provider=("Customer", *PROVIDER)), "Customer"),
        (vary(supplier=("Agent", *SUPPLIER)), "Agent"),
        (vary(provider=("Supplier", *PROVIDER)), "Harbour Clay School"),
        (vary(supplier=("Provider", *SUPPLIER)), "Teachable"),
    ],
)
def test_label_with_another_meaning_is_a_leftover(changed: MadeReceipt, leftover: str) -> None:
    assert leftover in list_leftovers(changed)


@pytest.mark.parametrize(
    "rows",
    [
        (PRODUCT, DISCOUNT, SUBTOTAL, (("Handling",), "$1"), TAX),
        (PRODUCT, PRODUCT, DISCOUNT, SUBTOTAL, TAX),
        (PRODUCT, DISCOUNT, TAX, SUBTOTAL),
        (PRODUCT, SUBTOTAL, DISCOUNT, TAX),
        (DISCOUNT, SUBTOTAL, TAX),
        (SUBTOTAL, TAX),
        (((), "$81"), DISCOUNT, SUBTOTAL, TAX),
    ],
)
def test_other_rows_are_not_certain(rows: tuple[Row, ...]) -> None:
    assert list_leftovers(vary(rows=rows))


def test_row_without_tax_is_incomplete() -> None:
    assert not list_leftovers(vary(rows=(PRODUCT, DISCOUNT, SUBTOTAL)))


@pytest.mark.parametrize(
    "changed",
    [
        replace_amount(0, "No$81"),
        replace_amount(0, "£81"),
        replace_amount(0, "81"),
        replace_amount(0, "-$81"),
        replace_amount(0, "$.81"),
        replace_amount(0, "$81.5"),
        replace_amount(0, "$1.234"),
        replace_amount(1, "$8.10"),
        replace_amount(1, "$-8.10"),
        replace_amount(3, "$7.29 x"),
        replace_label(3, "Tax (reduced)"),
        vary(total=(("Total (QQQ)",), "$80.19")),
        vary(total=(("Total (EUR)",), "$80.19")),
        vary(total=(("Total due (USD)",), "$80.19")),
        vary(total=(("Total (USD)",), "-$80.19")),
        vary(order=(NUMBER, "Purchased Date: 31 Feb 2031", ISSUED)),
        vary(order=(NUMBER, "Purchased Date: 05/04/2031", ISSUED)),
    ],
)
def test_value_in_another_form_is_a_leftover(changed: MadeReceipt) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize(
    "changed",
    [
        # A stray number or word directly below a text that may wrap.
        vary(order=(NUMBER, "5", PURCHASED, ISSUED)),
        vary(order=("Order Number: 70042 COPY", PURCHASED, ISSUED)),
        vary(contact=(*PLAIN.contact, "5")),
        vary(contact=(PLAIN.contact[0], "Sam Placeholder", "Paid")),
        vary(contact=(PLAIN.contact[0], "Samuel-", "the-second@mill.example.com")),
        vary(addresses=(*PLAIN.addresses[:4], "5")),
        vary(supplier=(*PLAIN.supplier, "5")),
        vary(rows=((("Glazing at Home (ID: 70007)", "5"), "$81"), DISCOUNT, SUBTOTAL, TAX)),
        # Without a heading, the product has no name.
        vary(heading=()),
        vary(payment=(*PLAIN.payment, "$5")),
        vary(supplier=(*PLAIN.supplier[:3], "Tax ID: Tax ID: ZZ000000099")),
        # The last lines tell which name belongs to the school, so all of them have to agree.
        vary(provider=("Provider", "Harbour Clay School", "Other Ltd")),
        vary(school=("Another School",)),
        vary(last=()),
        vary(last=(*PLAIN.last, "Paid")),
        vary(notice=("Paid", "5")),
        # A known label directly below a text could end it or be a part of it.
        vary(contact=(PLAIN.contact[0], "Sam Placeholder", "Billing Info")),
        vary(addresses=("Billing Info", "1 Road", "Delivery Address", "2 Road")),
        vary(addresses=("Delivery Address", "1 Road", "Tax ID: QQ777000042")),
        vary(payment=("Payment Method", "Order Number: 5")),
        vary(supplier=("Supplier", "Teachable", "Provider")),
        # An item that is broken over two pages.
        vary(rows=((BROKEN_NAME, "$81"), DISCOUNT, SUBTOTAL, TAX)),
        # A label at the top of a page could also be a line of the address.
        vary(addresses=("Billing Info", "1 Road", PAGE_BREAK, "Delivery Address", "2 Road")),
    ],
)
def test_text_that_belongs_to_nothing_is_a_leftover(changed: MadeReceipt) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize(
    "extra",
    [
        (400, 118, "Paid", USUAL),
        (200, 206.2, "5", USUAL),
        (450, 230, "Paid", USUAL),
        (290, 230, "Crossing the edge", USUAL),
        (104.6, 330, "5", USUAL),
        (300, 430, "$5", USUAL),
        (485.1, 450, "$5", USUAL),
        (104.6, 600, "Paid", USUAL),
        # Below the delivery address, but smaller than it.
        (302.2, 296, "Paid", 8),
        (104.6, 780, "Paid", USUAL),
        # Over another text, and between two lines.
        (110, 230.4, "Paid", USUAL),
        (302.2, 236, "Paid", USUAL),
    ],
)
def test_text_beside_the_data_is_a_leftover(extra: ExtraText) -> None:
    assert list_leftovers(vary(extra=(extra,)))
