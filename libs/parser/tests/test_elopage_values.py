"""Tests of the values of Invoice / elopage, and of texts and rows that do not belong where they are."""

from typing import TYPE_CHECKING, Any

import pytest
from elopage import PLAIN, change_number, list_leftovers, read_fields, vary, vary_row
from made_elopage import DISCOUNT, HEADER_ENDS, NOTES, PAYMENT_LEFT, PAYMENT_RIGHT, MadeRow

if TYPE_CHECKING:
    from made_elopage import ExtraText

CANCELLED = "Cancellation invoice for invoice no. KITE-0007 dated 2. January 2031"
UNCLEAR_AMOUNTS = (
    "1.234 CHF",
    "31.07 CHF",
    "31,0 CHF",
    "31,075 CHF",
    "1234,50 CHF",
    "031,07 CHF",
    ",50 CHF",
    "31,07",
    "CHF 31,07",
    "31,07 No$",
    "31,07 USD",
)


@pytest.mark.parametrize("printed", UNCLEAR_AMOUNTS)
def test_unclear_amount_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary_row(numbers=change_number(4, printed))) == [printed]


@pytest.mark.parametrize("end", HEADER_ENDS)
def test_digit_below_a_number_is_a_leftover(end: float) -> None:
    free = "0,00 CHF"
    numbers = ("1", free, "0,00 %", free, free)
    row = MadeRow(numbers=numbers)
    extra = (end - 3.336, 249.6, "7", 6)

    leftovers = list_leftovers(vary(rows=(row,), extra=(extra,)))
    assert "7" in leftovers


def test_unit_price_may_have_more_decimals() -> None:
    fields = read_fields(vary_row(numbers=change_number(1, "31,0671 CHF")))

    assert fields["items"][0]["net_unit_price"] == "31.0671"


@pytest.mark.parametrize("printed", ["1.5", "02", "2,", "2 x", "2 2"])
def test_unclear_quantity_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary_row(numbers=change_number(0, printed))) == [printed]


@pytest.mark.parametrize("printed", ["20 %", "20,00", "20.00 %", "-20,00 %"])
def test_unclear_rate_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary_row(numbers=change_number(2, printed))) == [printed]


@pytest.mark.parametrize("mark", ["***", "#", "5"])
def test_unknown_mark_at_the_rate_is_a_leftover(mark: str) -> None:
    numbers = change_number(2, f"20,00 % {mark}")

    assert list_leftovers(vary_row(numbers=numbers)) == [mark]


@pytest.mark.parametrize("place", range(5))
def test_row_without_all_numbers_is_a_leftover(place: int) -> None:
    assert "Kite building" in list_leftovers(vary_row(numbers=change_number(place, "")))


@pytest.mark.parametrize("position", ["2", "0", "1a", ""])
def test_row_with_a_wrong_number_is_a_leftover(position: str) -> None:
    assert "Kite building" in list_leftovers(vary_row(position=position))


def test_skipped_number_is_noticed() -> None:
    third = MadeRow(position="3")

    assert "3" in list_leftovers(vary(rows=(*PLAIN.rows, third)))


@pytest.mark.parametrize(
    ("printed", "day"),
    [("4. March 2031", "2031-03-04"), ("04.03.2031", "2031-03-04"), ("2031.03.04.", "2031-03-04")],
)
def test_date_is_read_in_one_way(printed: str, day: str) -> None:
    assert read_fields(vary(day=printed, has_payment=False))["issue_date"] == day


@pytest.mark.parametrize(
    "printed",
    ["3/4/2031", "03.14.2031", "2031.03.04", "4 March 2031", "4. Mar 2031", "4. Monday 2031", "31. April 2031"],
)
def test_unclear_date_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(day=printed, has_payment=False)) == [printed]


@pytest.mark.parametrize(
    "printed",
    [
        "time updated February 5, 2031 10:31",
        "time updated February 31, 2031 10:31",
        "time updated February 05, 2031 25:31",
        "time updated February 05, 2031",
        "created February 05, 2031 10:31",
        # spell-checker:disable-next-line -- the layout is also printed in German
        "time updated Montag, 05. Februar 2031, 10:31 Uhr",
        # spell-checker:disable-next-line -- the layout is also printed in German
        "time updated Montag, 35. Februar 2031, 10:31 Uhr",
    ],
)
def test_unclear_time_of_the_last_change_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(updated=printed))


@pytest.mark.parametrize(
    "line",
    [
        "Cancellation invoice for invoice no. KITE-0007 dated 32. January 2031",
        "Cancellation invoice for invoice no. KITE-0007 due 2. January 2031",
        "Cancellation invoice for invoice no. KITE-0007",
        "Cancellation invoice for invoice no. 2. January 2031",
        "Replacement invoice for invoice no. KITE-0007 dated 2. January 2031",
    ],
)
def test_other_line_about_an_invoice_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(title="Cancellation invoice", cancelled=line))


@pytest.mark.parametrize(
    ("changes", "leftover"),
    [
        ({"title": "Quote"}, "Quote"),
        ({"cancelled": CANCELLED}, CANCELLED),
        ({"shop": ("R" * 33, "VAT ID XX5")}, "VAT ID XX5"),
        ({"buyer": ("Kim", "Invoice No: 5", "9 Made-up Road")}, "Invoice No: 5"),
        ({"buyer": ("Kim", f"VAT ID: {'3' * 117}", "Customer ID: 5")}, "Customer ID: 5"),
        ({"number": "8" * 82, "has_payment": False, "customer": ("Offer: 5",)}, "Offer: 5"),
        ({"title": "Credit note"}, "Credit note"),
        ({"words": {"date": "Due Date:"}}, "Due Date: 3. February 2031"),
        ({"words": {"number": "Quote:", "date": "Valid until:"}}, "Quote: KITE-0031"),
        ({"words": {"net": "Discount", "small_rate": "Fee %", "vat": "Deposit"}}, "Discount"),
        ({"words": {"total": "Deposit", "vat_total": "Late fee"}}, "Deposit"),
        ({"seller": (*PLAIN.seller, "Phone 5")}, "Phone 5"),
        ({"seller": (*PLAIN.seller, "VAT ID")}, "VAT ID"),
        ({"seller": ("Kites Test Ltd", "Fee VAT ID XX31")}, "Fee VAT ID XX31"),
        ({"buyer": (*PLAIN.buyer, "Phone 5")}, "Phone 5"),
        ({"shop": ("kite-shop", "Fee")}, "Fee"),
        ({"number": "KITE Customer ID: 5"}, "Invoice No: KITE Customer ID: 5"),
        ({"number": "KITE-0031           COPY"}, "COPY"),
        ({"customer": ("Order: 5",)}, "Order: 5"),
        ({"customer": ("Customer ID: 5", "Fee")}, "Fee"),
        ({"notes": ("Pay by card.",)}, "Pay by card."),
        ({"notes": (*NOTES, "Paid")}, "Paid"),
        ({"words": {"number": "Customer ID:", "customer_id": "Invoice No:"}}, "Customer ID: KITE-0031"),
        ({"words": {"total": "Vat total", "vat_total": "Total"}}, "Vat total"),
        ({"words": {"net": "VAT", "vat": "Subtotal Net"}}, "Subtotal Net"),
        ({"rates": (("20,00 %", "", "12,01 CHF"),)}, "20,00 %"),
        ({"rates": (("20,00 %", "60.09 CHF", "12,01 CHF"),)}, "60.09 CHF"),
        ({"sums": ("60,09 CHF", "12.01 CHF")}, "12.01 CHF"),
        ({"sums": ("60,09 CHF", "")}, "Vat total"),
        ({"total": "72.10 CHF"}, "72.10 CHF"),
        ({"rows": (MadeRow(details=("Workshop, and no more", "Fee 5,00 CHF")), DISCOUNT)}, "Fee 5,00 CHF"),
        ({"rows": (MadeRow(description=("Kite building", "Fee")), DISCOUNT)}, "Fee"),
    ],
)
def test_text_in_a_wrong_place_is_a_leftover(changes: dict[str, Any], leftover: str) -> None:
    assert leftover in list_leftovers(vary(**changes))


@pytest.mark.parametrize(
    ("changes", "leftover"),
    [
        ({"number": "KITE-0032"}, "KITE-0031"),
        ({"total": "72,11 CHF"}, "72,10 CHF"),
        ({"payment_right": (("Total:", "72.10 CHF"),)}, "72.10 CHF"),
        ({"payment_right": (*PAYMENT_RIGHT, ("Deposit:", "5,00 CHF"))}, "5,00 CHF"),
        ({"payment_left": (*PAYMENT_LEFT, ("Refunded:", ("05.02.2031",)))}, "Refunded:"),
        ({"payment_left": (*PAYMENT_LEFT, PAYMENT_LEFT[1])}, "Transaction ID:"),
        ({"payment_left": (("Received payment:", ("5",)),)}, "5"),
        ({"payment_left": (("Payment method:", ("PayPal", "Fee 5")),)}, "Fee 5"),
        ({"payment_left": (*PAYMENT_LEFT, ("", ("IBAN XX00 31",)))}, "IBAN XX00 31"),
        ({"payment_left": (("Bank Details:", ("Recipient: Kites",)), ("", ("SWIFT 31",)))}, "SWIFT 31"),
        ({"payment_left": (("Bank Details:", ("",)),)}, "Bank Details:"),
        ({"payment_left": (("Bank Details:", ("Recipient: PPPPPPPPPPPPPPPPP", "IBAN XX00 31")),)}, "IBAN XX00 31"),
        ({"payment_left": (("Payment method:", ("MMMMMMMMMMMMMMMMMMMM", "Bank Details: 5")),)}, "Bank Details: 5"),
    ],
)
def test_other_details_of_the_payment_are_leftovers(changes: dict[str, Any], leftover: str) -> None:
    assert leftover in list_leftovers(vary(**changes))


@pytest.mark.parametrize(
    "extra",
    [
        (300, 46.2, "Fee", 7.2),
        (440, 29.6, "Fee", 7.2),
        (200, 104.3, "Fee", 7.2),
        (200, 143.8, "COPY", 8.4),
        (180, 172.4, "COPY", 7.2),
        (119, 230, "Fee", 6),
        (200, 242.4, "Fee", 6),
        (320, 242.4, "7", 6),
        (380, 254, "7", 6),
        (95, 247.2, "7", 6),
        (125, 280, "Fee", 6),
        (430, 306, "Late fee   5,00 CHF", 7.2),
        (400, 318.3, "7", 6),
        (300, 357.4, "7", 6.6),
        (61.8, 372, "* Fee", 7.2),
        (61.8, 600, "7", 7.2),
        (63.6, 700, "7", 7.2),
    ],
)
def test_added_text_is_never_data(extra: ExtraText) -> None:
    text = " ".join(list_leftovers(vary(extra=(extra,))))

    assert extra[2].split()[0] in text


@pytest.mark.parametrize(
    "extra",
    [
        (140, 46.2, "Fee", 7.2),
        (300, 46.2, "7", 7.2),
        (61.8, 82, "Fee", 7.2),
        (300, 29.4, "Fee", 8.4),
        (480, 58, "7", 7.2),
    ],
)
def test_added_text_on_the_payment_page_is_never_data(extra: ExtraText) -> None:
    leftovers = list_leftovers(vary(late_extra=(extra,)))

    assert any(extra[2] in text for text in leftovers)
