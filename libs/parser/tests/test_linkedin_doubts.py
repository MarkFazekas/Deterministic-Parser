"""Tests what the schema Invoice / LinkedIn must not read, because it may be something else."""

from typing import TYPE_CHECKING

import pytest
from linkedin import (
    PLAIN,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    vary_cell,
    vary_item,
    vary_text,
    vary_total,
)

if TYPE_CHECKING:
    from made_linkedin import MadeInvoice

WORKSHOP, APRON, REBATE = PLAIN.items
SUBTOTAL, VAT, *REST = PLAIN.totals
SWAPPED = (SUBTOTAL, REST[0], VAT, *REST[1:])
DAY, SALE, INVOICE, MAIL = PLAIN.first_row
ADDRESS = PLAIN.address[0]
FEE = ("Late fee :", "EUR5.00")
SAM = ("Sam Placeholder",)
PLACE = ("00700, Nowhere",)
FIRST, SECOND = "first_row", "second_row"
DATE, TRANSACTION, NUMBER, EMAIL = range(4)
AMOUNT, PAID_ON, FREQUENCY, METHOD = range(4)
# The first line of the box in the plain invoice.
BOX_TOP = 269.55
MISTAKE = "amounts_do_not_add_up"


def has_leftover(invoice: MadeInvoice, text: str) -> bool:
    return any(text in leftover for leftover in list_leftovers(invoice))


@pytest.mark.parametrize(
    ("row", "place", "label"),
    [
        (FIRST, DATE, "Due Date"),
        (FIRST, DATE, "Transaction Date"),
        (FIRST, TRANSACTION, "Invoice Number"),
        (FIRST, NUMBER, "Order Number"),
        (FIRST, EMAIL, "Seller Email"),
        (SECOND, AMOUNT, "Refunded"),
        (SECOND, PAID_ON, "Effective Date"),
        (SECOND, FREQUENCY, "Next Payment"),
        (SECOND, METHOD, "Refund Method"),
    ],
)
def test_other_label(row: str, place: int, label: str) -> None:
    _, texts = getattr(PLAIN, row)[place]
    changed = vary_cell(row, place, (label, texts))

    assert has_leftover(changed, label)


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary(first_row=(DAY, INVOICE, SALE, MAIL)), "Transaction ID"),
        (vary(buyer=("Shipped To", SAM, PLACE)), "Shipped To"),
        (vary(tax_id=("Seller Tax ID", ("VAT: ZZ00700",))), "Seller Tax ID"),
        (vary(title=("Tax Credit Note from Maple Test Ltd.",)), "Tax Credit Note"),
        (vary(title=("Tax Invoice Draft",)), "Tax Invoice Draft"),
        (vary(title=("Tax Invoice from Maple Test Ltd. Canceled",)), "Canceled"),
        (vary(title=("Tax Invoice from Oak",)), "Oak"),
        (vary(address=()), "Maple Test Ltd."),
        (vary(summary="Refunds"), "Refunds"),
        (vary(headers=("Item", "Description", "Quantity", "Rate", "Price")), "Rate"),
        (vary(headers=("Item", "Description", "Rate", "Quantity", "Discount")), "Discount"),
        (vary_total(0, "Deposit :"), "Deposit"),
        (vary_total(1, "Levy : 20%"), "Levy"),
        (vary_total(1, "VAT : 20"), "20"),
        (vary_total(1, "VAT : 20% 5"), "20% 5"),
        (vary_total(2, "Estimate :"), "Estimate"),
        (vary_total(3, "Refund :"), "Refund"),
        (vary_total(4, "Credit :"), "Credit"),
        (vary(totals=SWAPPED), "Total"),
        (vary(totals=(*PLAIN.totals, FEE)), "Late fee"),
        (vary(totals=(SUBTOTAL, VAT, FEE, *REST)), "Late fee"),
        (vary(totals=PLAIN.totals[:4]), "Payment"),
        (vary(totals=PLAIN.totals[1:]), "Total"),
    ],
)
def test_structure_with_another_meaning(changed: MadeInvoice, left: str) -> None:
    assert has_leftover(changed, left)


@pytest.mark.parametrize(
    ("row", "place", "text"),
    [
        (FIRST, DATE, "13/4/2031"),
        (FIRST, DATE, "05/04/2031"),
        (FIRST, DATE, "5/4/2031 7"),
        (FIRST, DATE, "Paid"),
        (FIRST, TRANSACTION, "T00771 88"),
        (FIRST, TRANSACTION, "T00771 Invoice Number"),
        (FIRST, NUMBER, "Paid"),
        (FIRST, NUMBER, "5/4/2031"),
        (FIRST, NUMBER, "2031-05-04"),
        (FIRST, EMAIL, "sam@maple"),
        (FIRST, EMAIL, "sam@maple.example Paid"),
        (SECOND, AMOUNT, "EUR 144.00"),
        (SECOND, AMOUNT, "USD144.00"),
        (SECOND, AMOUNT, "EUR144"),
        (SECOND, AMOUNT, "EUR.50"),
        (SECOND, AMOUNT, "EUR1440.00"),
        (SECOND, AMOUNT, "-EUR144.00"),
        (SECOND, FREQUENCY, "Weekly Canceled"),
        (SECOND, METHOD, "CARD ****0000 Refunded"),
        (SECOND, METHOD, "Fax: 7"),
        (FIRST, EMAIL, "sam@maple.example7"),
    ],
)
def test_value_with_another_form(row: str, place: int, text: str) -> None:
    assert has_leftover(vary_text(row, place, text), text)


@pytest.mark.parametrize(
    "text", ["ZZ00700", "VAT:", "VAT: ZZ00700 7", "VAT: Paid", "Levy: ZZ00700", "VAT: ZZ00700 VAT: 5"]
)
def test_tax_number_with_another_form(text: str) -> None:
    tax_id = ("Customer Tax ID", (text,))

    assert has_leftover(vary(tax_id=tax_id), text)


@pytest.mark.parametrize(
    ("place", "amount"),
    [
        (0, "EUR120.00 7"),
        (0, "EUR1200.00"),
        (2, "EUR144.0"),
        (2, "XXX144.00"),
        (3, "USD144.00"),
        (4, "-EUR9.00"),
    ],
)
def test_amount_with_another_form(place: int, amount: str) -> None:
    assert has_leftover(vary_total(place, amount=amount), amount)


@pytest.mark.parametrize(
    "changed",
    [
        vary_text(SECOND, AMOUNT, "EUR143.00"),
        vary_total(0, amount="EUR121.00"),
        vary_total(1, amount="EUR25.00"),
        vary_total(3, amount="EUR100.00"),
        vary_total(4, amount="EUR9.00"),
        vary_item(0, price="EUR141.50"),
        # It is an item then, whose price is not taken off.
        vary_item(2, rate="EUR30.00", quantity="1", price="EUR30.00"),
        vary(items=(REBATE,)),
    ],
)
def test_contradiction(changed: MadeInvoice) -> None:
    assert set(list_warnings(changed)) == {MISTAKE}


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary_item(0, rate=""), "Bakery Workshop"),
        (vary_item(0, quantity=""), "Bakery Workshop"),
        (vary_item(0, price=""), "Bakery Workshop"),
        (vary_item(0, number=" "), "Bakery Workshop"),
        (vary_item(0, number="2"), "Bakery Workshop"),
        (vary_item(0, rate="-"), "Bakery Workshop"),
        (vary_item(0, quantity="-"), "Bakery Workshop"),
        (vary_item(0, quantity="2 7"), "Bakery Workshop"),
        (vary_item(0, quantity="1,00"), "Bakery Workshop"),
        (vary_item(0, rate="EUR70.2"), "Bakery Workshop"),
        # The second line would have fitted into the first one.
        (vary_item(0, name=("Bakery", "Workshop")), "Bakery"),
        (vary_item(0, name=("Bakery", "", "Workshop")), "Bakery"),
        # A discount is the last row, has a sign, and has neither a rate nor a quantity.
        (vary_item(1, rate="-", quantity="-", price="-EUR9.50"), "Apron"),
        (vary_item(2, price="EUR30.00"), "Rebate"),
        (vary_item(2, quantity="1"), "Rebate"),
        (vary_item(2, rate="EUR30.00", quantity="1"), "Rebate"),
        (vary_item(2, details=("May 4",)), "Rebate"),
        (vary(items=(WORKSHOP, APRON, REBATE, REBATE)), "Rebate"),
    ],
)
def test_row_that_is_not_clear(changed: MadeInvoice, left: str) -> None:
    assert has_leftover(changed, left)


def add_to_free_texts(text: str) -> list[MadeInvoice]:
    """Adds a line to each free text, or replaces one of its lines."""
    first, *others = PLAIN.notes
    return [
        vary(box=(*PLAIN.box, text)),
        vary(buyer=("Billed To", SAM, (text,))),
        vary(buyer=("Billed To", (text,), PLACE)),
        vary(notes=((*first, text), *others)),
        vary(notes=(*PLAIN.notes, (text,))),
        vary(address=(f"Maple Test Ltd., {text}",)),
    ]


@pytest.mark.parametrize(
    ("text", "left"),
    [
        ("VAT: 7", "VAT: 7"),
        ("Invoice Number 7", "Number 7"),
        ("8 Lane Billed To 7", "Billed"),
        ("Ay          Bee", "Bee"),
    ],
)
def test_label_or_gap_in_a_free_text(text: str, left: str) -> None:
    changed = add_to_free_texts(text)

    assert all(has_leftover(invoice, left) for invoice in changed)


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary(box=("Placeholder Bakery", "", "00700 Nowhere")), "Placeholder Bakery"),
        (vary(notes=(("A plan", "", "B plan"),)), "A plan"),
        (vary(address=(ADDRESS, "Paid")), "Paid"),
        (vary(buyer=("Billed To", (*SAM, "Paid"), PLACE)), "Paid"),
    ],
)
def test_line_that_may_be_another_text(changed: MadeInvoice, left: str) -> None:
    assert has_leftover(changed, left)


@pytest.mark.parametrize(
    "moves",
    [
        (14.4, 0, 0),
        (5, 0, 0),
        (-10, 0, 0),
        (0, 14.4, 0),
        (0, -10, 0),
        (0, 0, -10),
    ],
)
def test_row_at_another_place(moves: tuple[float, float, float]) -> None:
    """The place of a row tells whether something stands below the one before."""
    assert list_leftovers(vary(moves=moves))


@pytest.mark.parametrize("distance", [14.4, -8])
def test_totals_at_another_place(distance: float) -> None:
    assert has_leftover(vary(totals_move=distance), "Bakery Workshop")


@pytest.mark.parametrize("text", ["7", "Paid"])
@pytest.mark.parametrize(
    ("page", "left", "top"),
    [
        # Below, beside and above a value, below the last total, beside the notes, and between the parts.
        (1, 21, 125),
        (1, 163.875, 125),
        (1, 449.625, 125),
        (1, 100, 110.4),
        (1, 21, 214),
        (1, 240, 199.5),
        (1, 320, 440),
        (1, 415, 440),
        (1, 27.75, 480),
        (1, 390, 700),
        (1, 20.25, 60),
        (2, 20.25, 300),
        (2, 20.25, 68.6),
        (2, 400, 80.75),
        (2, 240, 759.75),
    ],
)
def test_stray_text(page: int, left: float, top: float, text: str) -> None:
    stray = (page, left, top, text, 12)

    assert has_leftover(vary(extra=(stray,)), text)


@pytest.mark.parametrize("place", [FREQUENCY, METHOD])
@pytest.mark.parametrize("text", ["Balance", "total", "VAT", "7", "5-4-2031", "Refunded", "Canceled"])
def test_word_that_is_no_frequency_and_no_method(place: int, text: str) -> None:
    assert has_leftover(vary_text(SECOND, place, text), text)


@pytest.mark.parametrize(
    "text",
    [
        "EUR144.00",
        "JPY144",
        "4-May-2031",
        "sam@maple.example",
        "Refund to CARD ****0000",
        "Total CARD ****0000",
    ],
)
def test_text_that_is_no_payment_method(text: str) -> None:
    assert has_leftover(vary_text(SECOND, METHOD, text), text)


@pytest.mark.parametrize("count", [4, 8])
@pytest.mark.parametrize("distance", [14.4, 30])
def test_text_below_a_long_box(count: int, distance: float) -> None:
    box = tuple(f"Bakery part {number}" for number in range(count))
    last_top = BOX_TOP + 14.4 * (count - 1)
    stray = (1, 315, last_top + distance, "Paid", 12)

    assert has_leftover(vary(box=box, extra=(stray,)), "Paid")


def test_item_name_may_have_a_label() -> None:
    items = read_fields(vary_item(1, name=("Total : 7",)))["items"]

    assert items[1]["name"] == "Total : 7"


def test_text_with_another_size_is_not_a_value() -> None:
    small = (1, 21, 110.4, "5/4/2031", 9)
    first_row = (("Effective Date", ()), SALE, INVOICE, MAIL)
    changed = vary(first_row=first_row, extra=(small,))

    assert has_leftover(changed, "5/4/2031")
