"""Tests that Invoice / Teachable leaves out what is not certain, instead of returning a wrong value."""

import re
from dataclasses import replace

import pytest
from made_receipts import LEFT, NARROW, PAGE_BREAK, SECOND, USUAL, ExtraText, Lines, MadeReceipt, Row, measure
from teachable import PLAIN, list_leftovers, read_complete, vary

PRODUCT, DISCOUNT, SUBTOTAL, TAX = PLAIN.rows
NUMBER, PURCHASED, ISSUED = PLAIN.order
BROKEN_NAME = ("Glazing at Home with a Very Patient", PAGE_BREAK, "Teacher")
BUYER = PLAIN.addresses[:2]
NOTICE = ("This invoice is subject to the reverse charge rule in the country of", "receipt.")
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


@pytest.mark.parametrize(
    "changed",
    [
        vary(addresses=(*BUYER, "Tax ID: QQ777000042 Order Number: 5")),
        vary(addresses=(*BUYER, "Tax ID: QQ777000042 Phone: 555")),
        vary(addresses=(*BUYER, "7 Fictional Road Tax ID: QQ777000042")),
        vary(addresses=("Delivery Address", "9 Fictional Road Order Number: 5")),
        vary(addresses=("Delivery Address", "Hut.Tax ID: 17")),
        vary(addresses=("Delivery Address", "9 Fictional Road", "(order number)")),
        vary(addresses=("Delivery Address", "9 Fictional Road", "(Total)")),
        vary(payment=("Payment Method", "Visa- *0010 Order Number: 5", "Sam Placeholder")),
        vary(payment=("Payment Method", "Visa- *0010", "Refunded: 07 Apr 2031")),
        vary(contact=("Contact Information", "Sam Placeholder Tax ID: 5", "sam@mill.example.com")),
        vary(supplier=(*PLAIN.supplier, "Phone: 5")),
        vary(notice=("Order Number: 5",)),
        vary(notice=("Refund to the Billing Info",)),
        replace_label(1, "Discount (CLAY) and more (X)"),
    ],
)
def test_text_with_another_label_is_a_leftover(changed: MadeReceipt) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize(
    "changed",
    [
        vary(addresses=(*BUYER, PAGE_BREAK, "5")),
        vary(addresses=(*BUYER, PAGE_BREAK, "Pickup Address", "9 Other Road")),
        vary(payment=(*PLAIN.payment[:2], PAGE_BREAK, "Sam Placeholder")),
        vary(supplier=(*PLAIN.supplier[:2], PAGE_BREAK, "1 Platform Street")),
    ],
)
def test_text_does_not_go_on_after_a_page_with_room(changed: MadeReceipt) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize("notice", [("Paid",), ("VAT ID: 17",), NOTICE])
def test_notice_after_a_page_with_room_is_a_leftover(notice: Lines) -> None:
    changed = vary(notice=(PAGE_BREAK, *notice))

    assert notice[0] in list_leftovers(changed)


def test_notice_after_a_full_page_is_read() -> None:
    supplier = ("Supplier", "Teachable", "1 Platform", "Street")
    # The address moves the total to the end of the page.
    address = ("Billing Info", *("7 Fictional Road",) * 28)
    changed = vary(addresses=address, supplier=supplier, supplier_edge=NARROW)
    printed = replace(changed, notice=(PAGE_BREAK, *NOTICE))

    texts = [text.text for text in read_complete(printed).variable_texts]
    assert "\n".join(NOTICE) in texts


@pytest.mark.parametrize(
    ("left", "baseline", "word"),
    [
        (LEFT, 226.4, "Sam"),
        (SECOND, 238.4, "7"),
        (SECOND, 226.4, "Fictional Mill"),
    ],
    ids=["contact", "address", "second gap"],
)
def test_small_print_in_a_gap_is_a_leftover(left: float, baseline: float, word: str) -> None:
    start = left + measure(word, USUAL) + 0.3
    small: ExtraText = (start, baseline, "5", 4)

    leftovers = " ".join(list_leftovers(vary(extra=(small,))))

    # The word stands beside it.
    assert re.search(rf"{word}\s?5", leftovers)


def test_text_below_the_narrow_supplier_is_a_leftover() -> None:
    supplier = ("Supplier", "Teachable", "Tax ID:", "ZZ000000099", "5")

    assert "5" in list_leftovers(vary(notice=NOTICE, supplier=supplier, supplier_edge=NARROW))
