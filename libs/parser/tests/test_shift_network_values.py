"""Tests of texts that Invoice / Shift Network must not take for data."""

import pytest
from made_orders import CLOSING_SIZE, MadeOrder
from shift_network import PLAIN, list_leftovers, read_fields, vary

LESSON, DISCOUNT = PLAIN.items
OUTSTANDING, DUE_NOW = PLAIN.balances
ACCESS, _, EMAIL, PHONE = PLAIN.closing
TOTAL_LABEL = "Total Purchases"
LONG_NUMBER = ("N1" * 14, "N" * 5)
LONG_PAYMENT = ("Paid Paid Paid Paid Paid Paid Paid Paid Paid Paid Paid in", "cash")
STRAY = "7"


def with_item(*cells: object) -> MadeOrder:
    """Replaces the second item."""
    return vary(items=(LESSON, cells))


def with_payment(*cells: object) -> MadeOrder:
    return vary(payments=(cells,))


@pytest.mark.parametrize(
    "changed",
    [
        vary(title="Credit Note"),
        vary(box_labels=("Print date", "Invoice #", "Due Date")),
        vary(box_labels=("Date", "Order #", "Due Date")),
        vary(box_labels=("Due Date", "Invoice #", "Date")),
        vary(buyer_label="SHIP TO:"),
        vary(total=("Subtotal", "$75.00")),
        vary(total=("Total Payments & Adjustments", "$75.00")),
        vary(balances=(DUE_NOW, OUTSTANDING)),
        vary(balances=(OUTSTANDING, ("Late Fee", "$5.00"), DUE_NOW)),
        vary(balances=(OUTSTANDING, ("Balance Due Later", "$25.00"))),
        vary(payments_heading="Payments Due", dues_heading="Payments Made"),
        vary(payments_heading="Refunds Made"),
    ],
)
def test_label_with_another_meaning(changed: MadeOrder) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize(
    "amount",
    ["$.75", "$75.000", "$ 75.00", "No$75.00", "$-75.00", "75.00", "$1234.00", "$1,23.00", "XYZ 75.00"],
)
def test_total_that_is_not_certain(amount: str) -> None:
    changed = vary(total=(TOTAL_LABEL, amount))

    assert TOTAL_LABEL in list_leftovers(changed)


def test_total_in_another_currency_than_the_rows() -> None:
    changed = vary(total=(TOTAL_LABEL, "US$75.00"))

    assert "$80.00" in list_leftovers(changed)


@pytest.mark.parametrize(
    ("changed", "leftover"),
    [
        (with_item("1", ("Clay",), "", "$1.00"), "$1.00"),
        (with_item("", ("Clay",), "$1.00", "$1.00"), "$1.00"),
        (with_item("1", ("Clay",), "$1.00", ""), "$1.00"),
        (with_item("1", ("Clay",), "EUR 1.00", "$1.00"), "EUR 1.00"),
        (with_item("1", ("Clay",), "$1.234", "$1,234.00"), "$1.234"),
        (with_item("1.234", ("Clay",), "$5.00", "$1.23"), "1.234"),
        (with_item("1", ("A      gap",), "$1.00", "$1.00"), "gap"),
        (with_item("1", ("W" * 40,), "$1.00", "$1.00"), "W" * 40),
        (with_item("1 7", ("Clay",), "$1.00", "$1.00"), "1 7"),
        (with_item("1", (f"{TOTAL_LABEL} 5",), "$1.00", "$1.00"), f"{TOTAL_LABEL} 5"),
        (with_item("1", ("", "Clay"), "$1.00", "$1.00"), "Clay"),
        (with_payment("5/6/2031", ("Cash", STRAY), "$50.00"), STRAY),
        (with_payment("05/06/2031", ("Cash",), "$50.00"), "05/06/2031"),
        (with_payment("13/6/2031", ("Cash",), "$50.00"), "13/6/2031"),
        (with_payment("5/6/2031", ("",), "$50.00"), "$50.00"),
        (with_payment("5/6/2031", ("W" * 40,), "$50.00"), "5/6/2031"),
        (with_payment("5/6/2031", (TOTAL_LABEL,), "$50.00"), TOTAL_LABEL),
        (vary(due_day="13/06/2031"), "13/06/2031"),
        (vary(due_day="5/6/2031"), "5/6/2031"),
        (vary(day="05/06/2031"), "05/06/2031"),
        (vary(number=("70311", STRAY)), STRAY),
        (vary(buyer=("Sam Placeholder", "TO: Alex")), "TO: Alex"),
        (vary(seller=("Maple", "Payments Due 5")), "Payments Due 5"),
    ],
)
def test_what_is_not_certain_is_a_leftover(changed: MadeOrder, leftover: str) -> None:
    joined = " | ".join(list_leftovers(changed))

    assert leftover in joined


@pytest.mark.parametrize("place", range(4))
@pytest.mark.parametrize("text", ["Customer Support Phone: 5", "5"])
def test_line_directly_below_a_paragraph(place: int, text: str) -> None:
    above = PLAIN.closing[: place + 1]
    changed = vary(closing=(*above, (11.25, text)))

    assert text in list_leftovers(changed)


def test_small_word_beside_a_header() -> None:
    changed = vary(extra=((62, 283.6, "Late", 9),))

    assert "Qty Late" in list_leftovers(changed)


@pytest.mark.parametrize("place", range(4))
def test_second_label_on_the_line_of_a_paragraph(place: int) -> None:
    space, line = PLAIN.closing[place]
    longer = f"{line} Fax: 5"
    above = PLAIN.closing[:place]
    changed = vary(closing=(*above, (space, longer)))

    assert longer in list_leftovers(changed)


@pytest.mark.parametrize(
    "closing",
    [
        (ACCESS, PHONE, EMAIL),
        (ACCESS, EMAIL, EMAIL),
        ((60, ACCESS[1]),),
        ((ACCESS[0], "Customer Support Phone:"),),
        ((ACCESS[0], "Customer Support Email: ask@maple.example.com 5"),),
        ((ACCESS[0], "Access to Your Purchase: later"),),
    ],
    ids=["order", "twice", "far away", "without a value", "text behind an address", "no address"],
)
def test_paragraphs_that_are_not_certain(closing: tuple[tuple[float, str], ...]) -> None:
    leftovers = list_leftovers(vary(closing=closing))

    assert closing[-1][1] in leftovers


@pytest.mark.parametrize(
    ("left", "top", "size"),
    [
        (60, 163.86, 9),
        (300, 163.86, 9),
        (39, 152, 9),
        (39, 195.36, 9),
        (36.75, 140, 9),
        (398, 99.36, 9),
        (398, 69.36, 9),
        (55, 327.4, 9),
        (445, 338, 9),
        (512, 338, 9),
        (39, 338, 9),
        (62, 281.8, 11.25),
        (145, 501, 9),
        (87.09, 300, 9),
        (181.64, 410, 9),
        (120, 380, 11.25),
        (34.5, 700, CLOSING_SIZE),
        (34.5, 480, CLOSING_SIZE),
    ],
)
def test_stray_number(left: float, top: float, size: float) -> None:
    changed = vary(extra=((left, top, STRAY, size),))

    assert STRAY in " ".join(list_leftovers(changed))


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(number=LONG_NUMBER), "invoice_number", "\n".join(LONG_NUMBER)),
        (vary(seller=("Maple",)), "seller", "Maple"),
        (with_payment("5/6/2031", LONG_PAYMENT, "$50.00"), "total_payments", "50.00"),
    ],
)
def test_data_is_returned_as_printed(changed: MadeOrder, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


def test_numbers_that_are_clear_because_they_agree() -> None:
    changed = vary(items=(("1.234", ("",), "$1.255", "$1.55"),))

    item = {"quantity": "1.234", "unit_price": "1.255", "total": "1.55"}

    assert read_fields(changed)["items"] == [item]
