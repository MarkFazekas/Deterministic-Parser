"""Tests of what is not certain in the invoices of Invoice / WooCommerce, so that it stays a leftover."""

from dataclasses import replace

import pytest
from made_shops import LEFT, PRICE, QUANTITY, MadeShop
from woocommerce import (
    PLAIN,
    is_complete,
    is_left,
    list_warnings,
    vary,
    with_amounts,
    with_detail,
    with_item,
    with_items,
    with_value,
)

EURO = "\N{EURO SIGN}"
JUG, CUP = PLAIN.items
SUBTOTAL, TOTAL = PLAIN.totals
MANY = (replace(JUG, amount=f"1.00 {EURO}"),) * 20
TWENTY = with_items(MANY, f"20.00 {EURO}")


@pytest.mark.parametrize("stray", ["Paid", "7"])
@pytest.mark.parametrize(
    ("left", "top"),
    [
        (57, 40),
        (346.6, 20),
        (520, 33.4),
        (346.6, 73.9),
        (200, 104.9),
        (56.7, 90),
        (250, 138.3),
        (520, 139.1),
        (443, 210),
        (LEFT, 225),
        (150, 246.3),
        (300, 267.3),
        (400, 267.3),
        (510, 267.3),
        (LEFT, 280.8),
        (QUANTITY, 280.8),
        (PRICE, 280.8),
        (LEFT, 310),
        (QUANTITY, 347),
        (510, 336.3),
        (PRICE, 371.5),
        (290, 500),
        (290, 747.6),
        (500, 761.1),
        (290, 788.1),
        (290, 820),
    ],
)
def test_stray_text(left: float, top: float, stray: str) -> None:
    assert not is_complete(vary(extra=((left, top, stray, 9),)))


@pytest.mark.parametrize("top", [15, 37.1, 50.6, 200, 500])
@pytest.mark.parametrize("left", [LEFT, QUANTITY, PRICE])
def test_stray_text_on_the_last_page(left: float, top: float) -> None:
    assert is_complete(TWENTY)
    stray = (left, top, "Paid", 9)
    assert not is_complete(replace(TWENTY, late_extra=(stray,)))


@pytest.mark.parametrize("place", range(5))
@pytest.mark.parametrize("stray", ["Paid", "88"])
def test_text_below_a_value(place: int, stray: str) -> None:
    label, lines = PLAIN.details[place]

    assert not is_complete(with_detail(place, label, *lines, stray))


@pytest.mark.parametrize("place", range(5))
@pytest.mark.parametrize("behind", [" 88", " Fax: 23", " Total", " Order Number: 5", "      Paid"])
def test_text_behind_a_value(place: int, behind: str) -> None:
    label, (text,) = PLAIN.details[place]

    assert not is_complete(with_detail(place, label, text + behind))


@pytest.mark.parametrize("place", range(4))
@pytest.mark.parametrize("text", ["Paid", "03/05/2031", "2031-05-03", "May 32, 2031", "Mai 2031"])
def test_value_of_another_form(place: int, text: str) -> None:
    assert is_left(text, with_value(place, text))


@pytest.mark.parametrize(
    "order",
    ["10234", "01324", "012344", "00234", "21034", "03214"],
)
def test_known_details_at_other_places(order: str) -> None:
    details = [PLAIN.details[int(place)] for place in order]

    assert not is_complete(vary(details=tuple(details)))


@pytest.mark.parametrize(
    "amount",
    [
        "12 700 Ft",
        "12,700 Ft",
        "12.700 Ft",
        "012700 Ft",
        "-12700 Ft",
        "12700 Ft 5",
        "12700 Ft5",
        "12700",
        "Ft 12700",
        "12700 No$",
        "12700 Paid",
        ".50 $",
        f"127.5 {EURO}",
        f"127 {EURO}",
        f"127,50 {EURO}",
        f"1.275 {EURO}",
    ],
)
def test_amount_of_another_form(amount: str) -> None:
    first = amount.partition(" ")[0]

    assert is_left(first, with_amounts(amount))


@pytest.mark.parametrize(
    "changed",
    [
        with_item("Clay", amount="1290.50 $"),
        with_item("Clay", quantity=""),
        with_item("Clay", amount=""),
        with_item("Clay", quantity="2 5"),
        with_item("Clay", quantity="two"),
        with_item("Clay", quantity="-2"),
        with_item("Clay", quantity="1.000"),
        with_item("Clay", quantity="12.500"),
        with_item("Clay", "7"),
        with_item("Clay      Paid"),
        vary(headers=("Product", "Price", "Quantity")),
        vary(totals=(TOTAL, SUBTOTAL)),
        vary(totals=(TOTAL,)),
        vary(totals=(SUBTOTAL, ("Shipping", f"0.00 {EURO}"), TOTAL)),
        vary(totals=(SUBTOTAL, TOTAL, ("Refunded", f"0.00 {EURO}"))),
        vary(title="INVOICE Canceled"),
    ],
)
def test_other_rows(changed: MadeShop) -> None:
    assert not is_complete(changed)


@pytest.mark.parametrize("name", ["seller", "buyer", "footer"])
@pytest.mark.parametrize("line", ["Invoice Number: 5", "8 Lane, order date: 5", "Total: 17", "Maple      Paid"])
def test_known_label_or_gap_in_a_free_text(name: str, line: str) -> None:
    first = line.partition(" ")[0]
    changed = vary(**{name: ("Sam", line, "Nowhere")})

    assert is_left(first, changed)


@pytest.mark.parametrize("name", ["seller", "buyer"])
def test_label_with_a_short_number_in_an_address(name: str) -> None:
    """The label is printed with a colon, but a missing one makes the value no part of the address."""
    assert is_left("Order", vary(**{name: ("Sam", "Order Number 7031")}))


def test_words_of_a_label_in_the_text_at_the_end() -> None:
    changed = vary(footer=("Sam", "Please quote the order number."))

    assert [code for code, _ in list_warnings(changed)] == ["labelled_line_in_text"]


@pytest.mark.parametrize(
    "lines",
    [
        ("Tax Number: 5", "Tax Number: 7"),
        ("Tax Number: EX5 Fax: 23",),
        ("Tax Number: EX5 88",),
        ("Tax Number: Paid",),
        ("Tax Number: 03/05/2031",),
        ("Tax Number:",),
        ("Tax Number:", "EX5"),
    ],
)
def test_unclear_tax_number(lines: tuple[str, ...]) -> None:
    assert is_left("Tax Number:", vary(buyer=("Sam", *lines, "Nowhere")))


def test_text_on_a_page_after_one_with_space() -> None:
    assert is_left("Good to know", vary(has_footer_page=True))


def test_line_below_a_description_that_had_space() -> None:
    items = (replace(JUG, names=("Clay", "Paid")), CUP)

    assert is_left("Paid", vary(items=items))
