"""Tests of the texts and amounts that version 0002 of Invoice / Transaction Details reads."""

import pytest
from boxed_transactions import (
    MOMENT,
    PLAIN,
    list_warnings,
    read_fields,
    vary,
    vary_field,
    vary_item,
    vary_row,
    without,
)
from transaction_details import BRUSH, FIELDS, TILE

DATE, TYPE, _, *BELOW = PLAIN.fields


@pytest.mark.parametrize(
    ("lines", "clock"),
    [
        (("24 September 2031 at", "11:07:08 PM CET"), "23:07:08"),
        (("24 May 2031 at 3:07:08 AM", "CET"), "03:07:08"),
    ],
)
def test_line_of_the_date_that_ends_elsewhere(lines: tuple[str, ...], clock: str) -> None:
    fields = read_fields(vary_field("Date", *lines))

    assert fields["transaction_time"] == clock
    assert fields["time_zone"] == "CET"


def test_date_without_a_time_zone() -> None:
    day, _ = MOMENT

    assert read_fields(vary_field("Date", day, "PM")) == without("time_zone")


def test_invoice_id_that_wraps() -> None:
    lines = ("4f7aa0c1-22d3-4e54-9c65-", "98d7e6f5a4b3")

    fields = read_fields(vary_field("Invoice ID", *lines))

    assert fields["invoice_number"] == "\n".join(lines)


def test_transaction_id_with_the_other_label() -> None:
    moved = ("Invoice ID", ("TEST0TRANSACTION1",))
    made = vary(fields=(DATE, TYPE, moved, BELOW[0]))
    message = (
        '"TEST0TRANSACTION1" is printed as the invoice ID, but it stands where the transaction ID is missing. It is '
        "returned as the transaction ID."
    )

    assert read_fields(made) == without("invoice_number")
    assert list_warnings(made) == [message]


def test_cells_that_wrap() -> None:
    name = ("A pottery tile with a", "long name, painted", "by hand")
    first, second = PLAIN.items
    numbers = first[2:]
    item = (("Item # QA-", "70010000700100"), name, *numbers)
    changed = {**TILE, "item_id": "QA-\n70010000700100", "name": "\n".join(name)}

    fields = read_fields(vary(items=(item, second)))

    assert fields["items"] == [changed, BRUSH]


def test_hint_about_tracking_that_wraps() -> None:
    first = "Add the number of each parcel to this page, so that you and the seller can both follow it on its long way"

    assert read_fields(vary(tracking=(f"{first} to your own quiet", "neighbourhood."))) == FIELDS


def test_name_of_the_receiver_that_wraps() -> None:
    name = (
        "Maple Test Goods and Every Other Thing That Somebody Could Ever Need for a Kitchen or a Workshop by the Water"
    )
    lines = (name, "Riverside", "hello@maple.example")
    fields = read_fields(vary(title="", receiver=lines))

    assert fields["receiver"] == f"{name}\nRiverside"
    assert fields["receiver_contact"] == "hello@maple.example"


def test_unknown_label_in_the_address_is_a_warning() -> None:
    made = vary(address=("Sam Placeholder", "VAT Number: 17", "Nowhere"))
    message = '"VAT Number: 17" looks like a label with a value. It is returned as a part of the text around it.'

    assert read_fields(made)["billing_address"] == "Sam Placeholder\nVAT Number: 17\nNowhere"
    assert list_warnings(made) == [message]


def test_name_in_the_title_that_is_not_the_receiver() -> None:
    warnings = list_warnings(vary(title="Payment sent to Cedar Test Goods"))

    assert warnings == ["The name in the title is not that of the receiver."]


def test_fee_keeps_its_sign() -> None:
    fee = ("Sample Pay Transaction Fee", "-$1,15 USD")
    net = ("Net Amount", "-$56,25 USD")
    others = PLAIN.rows[:-2]
    made = vary(rows=(*others, fee, net))

    fields = read_fields(made)

    assert fields["transaction_fee"] == "-1.15"
    assert fields["net_amount"] == "-56.25"
    assert not list_warnings(made)


def test_rows_that_do_not_add_up_are_a_warning() -> None:
    warnings = list_warnings(vary_row("Sales Tax", "-$3,20 USD"))

    assert warnings == ["The gross amount at the top is -55.10, but the rows of the details add up to -55.20."]


def test_item_that_is_not_its_product_is_a_warning() -> None:
    warnings = list_warnings(vary_item(2, "3"))

    assert warnings == ["The price of item 1 times its quantity is 63.90, but its subtotal is 42.60."]
