"""Tests what the schema Invoice / Terms and Notes must not read, because it may be something else."""

import pytest
from deterministic_parser import SHIPPED_LIBRARY, Complete, UnknownLayout, parse_pdf
from made_statements import measure
from made_terms_receipts import (
    BESIDE,
    LEFT,
    PAGE_BREAK,
    PRICE_RIGHT,
    QUANTITY_MIDDLE,
    RIGHT,
    TABLE_LEFT,
    TOTALS,
    USUAL,
    MadeReceipt,
    make_receipt,
)
from terms_and_notes import (
    DISCOUNT,
    EMPTY,
    OLD,
    OLD_EMPTY,
    PLAIN,
    SUBTOTAL,
    TOTAL,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
)

POTTERY, CLAY = PLAIN.items
PAID = PLAIN.last
# Baselines of the plain receipt.
FIRST_ITEM = 349.7
SECOND_ITEM = 404.4
STRAYS = ((PLAIN, "7"), (OLD, "Paid"))


def is_complete(receipt: MadeReceipt) -> bool:
    return isinstance(parse_pdf(make_receipt(receipt), SHIPPED_LIBRARY), Complete)


@pytest.mark.parametrize("title", ["INVOICE", "CREDIT NOTE", "RECEIPT COPY", "RECEIPT Refunded", "Receipt"])
def test_another_title(title: str) -> None:
    assert isinstance(parse_pdf(make_receipt(vary(title=title)), SHIPPED_LIBRARY), UnknownLayout)


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary(buyer=("Shipped to", "Sam")), "Shipped to"),
        (vary(number=("Ticket No", "T-501")), "Ticket No"),
        (vary(day=("Date Due", "May 3, 2031")), "Date Due"),
        (vary(number=PLAIN.day, day=PLAIN.number), "Receipt No"),
        (vary(rows=(SUBTOTAL, ("Fee", "-$18.25"), TOTAL)), "Fee"),
        (vary(rows=(SUBTOTAL, DISCOUNT, ("Deposit (USD)", "$79.25"))), "Deposit"),
        (vary(rows=(SUBTOTAL, DISCOUNT, TOTAL, TOTAL)), "Total (USD)"),
        (vary(rows=(SUBTOTAL, TOTAL, DISCOUNT)), "Discount"),
        (vary(rows=(SUBTOTAL, DISCOUNT, DISCOUNT, TOTAL)), "Discount"),
        (vary(rows=(DISCOUNT, SUBTOTAL, TOTAL)), "Discount"),
        (vary(last=("Amount Due (USD)", "$79.25")), "Amount Due"),
        (vary(OLD, last=("Estimate (USD)", "$79.25")), "Estimate"),
        (vary(headers=("ITEM NAME", "FEE", "QTY", "SUBTOTAL")), "FEE"),
        (vary(headers=("ITEM NAME", "PRICE", "SUBTOTAL", "QTY")), "PRICE"),
    ],
)
def test_label_with_another_meaning(changed: MadeReceipt, left: str) -> None:
    assert any(left in leftover for leftover in list_leftovers(changed))


@pytest.mark.parametrize(
    "changed",
    [
        # The paid amount never stands in the older form, and a total above it neither.
        vary(OLD, last=PAID),
        vary(OLD, rows=PLAIN.rows, last=PAID),
        vary(last=TOTAL),
        vary(rows=(SUBTOTAL, DISCOUNT), last=TOTAL),
        # Each sign of the older form alone.
        vary(is_old=True),
        vary(totals_space=30),
        vary(number_move=6),
        vary(OLD, totals_space=0),
        vary(OLD, number_move=0),
        vary(EMPTY, totals_space=30),
        vary(OLD_EMPTY, totals_space=0),
    ],
)
def test_mixture_of_the_two_forms(changed: MadeReceipt) -> None:
    assert not is_complete(changed)


@pytest.mark.parametrize(
    "amount", ["$79", "$79.250", "$1000.00", "$.50", "-$79.25", "79.25", "\N{POUND SIGN}79.25", "$79.25 7", "US$79.25"]
)
def test_amount_that_does_not_fit(amount: str) -> None:
    subtotal = (POTTERY[0], *POTTERY[1:3], amount)

    assert not is_complete(vary(items=(subtotal, CLAY)))
    assert not is_complete(vary(rows=(("Subtotal", amount), DISCOUNT, TOTAL)))
    assert not is_complete(vary(rows=(SUBTOTAL, DISCOUNT, ("Total (USD)", amount))))


@pytest.mark.parametrize("label", ["Amount Paid (EUR)", "Amount Paid (ABC)", "Amount Paid", "Amount Paid (USD) (USD)"])
def test_currency_that_is_not_clear(label: str) -> None:
    assert not is_complete(vary(last=(label, "$79.25")))


@pytest.mark.parametrize("discount", ["$18.25", "- $18.25", "$-18.25"])
def test_discount_without_its_sign(discount: str) -> None:
    assert not is_complete(vary(rows=(SUBTOTAL, ("Discount", discount), TOTAL)))


@pytest.mark.parametrize("missing", [1, 2, 3])
def test_item_without_a_number(missing: int) -> None:
    numbers = list(CLAY)
    numbers[missing] = ""

    assert not is_complete(vary(items=(POTTERY, tuple(numbers))))


@pytest.mark.parametrize("number", ["Paid", "T-501 Paid", "T-501 88", "03/04/2031", "2031-04-03", "Order: 5"])
def test_receipt_number_with_another_form(number: str) -> None:
    assert not is_complete(vary(number=("Receipt No", number)))


@pytest.mark.parametrize(
    "day", ["May 32, 2031", "Mai 3, 2031", "05/03/2031", "M 3, 2031", "May 3, 2031 7", "May 03, 2031"]
)
def test_date_with_another_form(day: str) -> None:
    assert not is_complete(vary(day=("Date Paid", day)))


@pytest.mark.parametrize("name", ["number", "day"])
def test_text_below_a_value(name: str) -> None:
    lines = (*getattr(PLAIN, name), "7")

    assert not is_complete(vary(**{name: lines}))


@pytest.mark.parametrize(
    "changed",
    [
        vary(buyer=("Billed to", "Sam", "Receipt No 17")),
        vary(buyer=("Billed to", "Sam", "Total: 17")),
        vary(buyer=("Billed to", "Sam, date paid May 3")),
        vary(seller_details=("7Date Paid",)),
        vary(seller_details=("Date Paid", "May 4, 2031")),
        vary(terms=("Terms & Notes", "Bring an apron.", "Amount Paid (USD) $5.00")),
        vary(terms=("Terms & Notes", "Total: $5.00")),
        vary(terms=("Terms & Notes", "Bring an apron.", "Terms & Notes")),
    ],
)
def test_known_label_inside_a_free_text(changed: MadeReceipt) -> None:
    assert not is_complete(changed)


@pytest.mark.parametrize(
    ("name", "line"),
    [
        ("seller_details", "VAT ID: 17"),
        ("seller_details", "Total USD 17"),
        ("buyer", "VAT ID: 17"),
        ("terms", "Refunded: $79.25"),
        ("terms", "Balance due: $79.25"),
        ("terms", "Due Date: June 1, 2031"),
    ],
)
def test_unknown_label_in_a_free_text(name: str, line: str) -> None:
    lines = (*getattr(PLAIN, name), line)
    changed = vary(**{name: lines})

    assert read_fields(changed)[name].endswith(f"\n{line}")
    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("stray", STRAYS, ids=["new", "old"])
@pytest.mark.parametrize(
    ("left", "baseline"),
    [
        # Beside the title, the seller, the buyer and the date.
        (LEFT, 69.2),
        (300, 125.8),
        (100, 253),
        (300, 250),
        # Behind the name of an item, below its price, its quantity and its name.
        (120, FIRST_ITEM),
        (PRICE_RIGHT - 5.8, FIRST_ITEM + 15),
        (QUANTITY_MIDDLE - 2.9, FIRST_ITEM + 15),
        (TABLE_LEFT, FIRST_ITEM + 30),
        # Between the items and the totals, and beside, between and below the totals.
        (TABLE_LEFT, SECOND_ITEM + 15),
        (TOTALS, SECOND_ITEM + 25),
        (LEFT, 445),
        (500, 445),
        (LEFT, 560),
    ],
)
def test_stray_text(stray: tuple[MadeReceipt, str], left: float, baseline: float) -> None:
    plain, text = stray
    extra = (left, baseline, text, USUAL)

    assert not is_complete(vary(plain, extra=(extra,)))


@pytest.mark.parametrize("quantity", ["71", "17", "1 7"])
def test_digit_beside_a_quantity(quantity: str) -> None:
    """The quantity stays where it is, so a digit more moves the middle."""
    left = QUANTITY_MIDDLE - measure("1", USUAL) / 2
    if quantity.endswith("1"):
        left -= measure("7", USUAL)
    item = (("Clay",), "$7.50", "", "$7.50")
    extra = (left, SECOND_ITEM, quantity, USUAL)

    assert not is_complete(vary(items=(POTTERY, item), extra=(extra,)))


@pytest.mark.parametrize(
    ("price", "quantity", "subtotal", "is_read"),
    [
        ("$22.2222", "4,000,000.5", "$88,888,811.11", True),
        ("$22.2222", "4,000,000.5", "$88,888,811.71", False),
    ],
)
def test_price_that_nearly_touches_the_quantity(price: str, quantity: str, subtotal: str, *, is_read: bool) -> None:
    """The two are read only if the product proves where the one ends."""
    left = QUANTITY_MIDDLE - measure(quantity, USUAL) / 2
    assert 0 < left - PRICE_RIGHT < 0.4 * USUAL
    total = (("Subtotal", subtotal),)
    item = (("Clay",), price, quantity, subtotal)
    changed = vary(items=(item,), rows=total, last=("Amount Paid (USD)", subtotal))

    assert is_complete(changed) == is_read


@pytest.mark.parametrize(
    "late",
    [
        (TABLE_LEFT, 58, "Stray", USUAL),
        (LEFT, 20, "Stray", USUAL),
        (TOTALS, 47.4, "Stray", USUAL),
        (BESIDE, 47.4, "7", USUAL),
        (RIGHT - 5.9, 47.4, "7", USUAL),
    ],
)
def test_stray_text_at_the_top_of_the_next_page(late: tuple[float, float, str, float]) -> None:
    broken = ((f"{PAGE_BREAK}Clay",), *CLAY[1:])

    assert not is_complete(vary(items=(POTTERY, broken), late_extra=(late,)))


def test_name_that_goes_on_although_its_page_has_room() -> None:
    name = ("Clay", f"{PAGE_BREAK}and more")
    clay = (name, *CLAY[1:])

    assert not is_complete(vary(items=(POTTERY, clay)))


def test_unknown_heading_at_the_top_of_a_page() -> None:
    assert not is_complete(vary(terms=(f"{PAGE_BREAK}Late fee", "Five dollars")))
