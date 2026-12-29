"""Tests of page breaks and of labels inside the texts of Invoice / Digistore24."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from digistore24 import PLAIN, list_leftovers, list_warnings, read_fields, vary
from made_sales import PAGE_BREAK

if TYPE_CHECKING:
    from made_sales import MadeItem, MadeSale

_, CLAY = PLAIN.items
SERVICE_DATE = "Date of service performance: 05/24/2031"
CONDITIONS = "You have agreed to the following payment conditions: Pay once"
SOME_LABELS = ("Order no: 5", "Invoice no: 5", "Total sum: 5", "Net sum: 5", 'Discount code "5"')
PRICES = ("EUR 1.00", "1", "EUR 1.00")
# The items, the discount, the three totals and the date.
ITEM_COUNT = 4
ROWS = ("C-1", "C-2", "C-3", "C-4", "Discount", "Net sum:", "VAT (0%):", "Total sum:", SERVICE_DATE)
LONG_CODE = "W" * 24
# The description goes on at the next page.
BROKEN_LINES = ("Clay", PAGE_BREAK, "Paid")
BROKEN = vary(items=(("7001", BROKEN_LINES, *PRICES), CLAY))


def make_long(broken: int) -> MadeSale:
    """Makes an invoice in which one of the rows starts a new page."""
    rows = list(ROWS)
    rows[broken] = f"{PAGE_BREAK}{rows[broken]}"
    products = rows[:ITEM_COUNT]
    items = [(product, ("Clay",), *PRICES) for product in products]
    amounts = ("EUR 4.00", "EUR 0.00", "EUR 4.00")
    *labels, note = rows[ITEM_COUNT + 1 :]
    return vary(
        items=tuple(items),
        discount=(rows[ITEM_COUNT], "", "EUR 0.00"),
        totals=tuple(zip(labels, amounts, strict=True)),
        notes=((4, note),),
    )


@pytest.mark.parametrize("broken", range(len(ROWS)))
def test_every_row_can_start_a_page(broken: int) -> None:
    fields = read_fields(make_long(broken))
    numbers = [item["product_number"] for item in fields.pop("items")]  # type: ignore[attr-defined]

    assert numbers == ["C-1", "C-2", "C-3", "C-4"]
    assert (fields["discount"], fields["total"]) == ("0.00", "4.00")
    assert fields["service_date"] == "2031-05-24"


# One line of space can be left.
@pytest.mark.parametrize("room", [0, 10])
def test_description_goes_on_after_a_full_page(room: float) -> None:
    fields = read_fields(replace(BROKEN, room=room))

    assert repr("Clay\nPaid") in str(fields["items"])


def test_description_does_not_go_on_after_room() -> None:
    assert list_leftovers(replace(BROKEN, room=30)) == ["Paid"]


def test_note_after_a_page_with_room_is_a_leftover() -> None:
    notes = ((4, "Nothing here is real."), (1, f"{PAGE_BREAK}Paid"))

    assert "notes" in read_fields(vary(notes=notes))
    assert "Paid" in list_leftovers(vary(notes=notes, room=100))


def test_long_code_at_the_start_of_a_page() -> None:
    label = f'{PAGE_BREAK}Discount code "{LONG_CODE}"'
    fields = read_fields(vary(discount=(label, "", "EUR -19.90")))

    assert fields["discount_code"] == LONG_CODE


@pytest.mark.parametrize("line", SOME_LABELS)
@pytest.mark.parametrize("name", ["buyer", "footer", "items"])
def test_label_in_a_text_is_a_leftover(name: str, line: str) -> None:
    item: MadeItem = ("7001", ("Pottery lesson", line), "EUR 40.00", "2", "EUR 80.00")
    text = (item, CLAY) if name == "items" else ("Sam Placeholder", line)
    changed = vary(**{name: text})

    assert line in list_leftovers(changed)


def test_unknown_label_in_the_buyer_is_a_warning() -> None:
    changed = vary(buyer=("Sam Placeholder", "2nd Tax ID: 5"))

    assert read_fields(changed)["buyer"] == "Sam Placeholder\n2nd Tax ID: 5"
    assert list_warnings(changed) == ["labelled_line_in_text"]


def test_label_as_a_product_number_is_a_leftover() -> None:
    item: MadeItem = ("Order no: 5", ("Clay",), *PRICES)

    assert "Order no: 5" in list_leftovers(vary(items=(item, CLAY)))


@pytest.mark.parametrize("line", [*SOME_LABELS, SERVICE_DATE, CONDITIONS])
@pytest.mark.parametrize("line_count", [1, 2, 3])
def test_label_below_the_conditions_is_a_leftover(line_count: int, line: str) -> None:
    changed = vary(notes=((4, CONDITIONS), (line_count, line)))

    assert line in list_leftovers(changed)


def test_label_beside_the_conditions_is_a_leftover() -> None:
    line = f"You have agreed to the following payment conditions: {SERVICE_DATE}"

    assert list_leftovers(vary(notes=((4, line),))) == [line]
