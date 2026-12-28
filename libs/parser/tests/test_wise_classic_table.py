"""Tests of the items of Invoice / Wise Classic, with made-up invoices."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from wise_classic import PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_classic_invoices import ClassicInvoice, ExtraText

CHAIR, CUSHION = PLAIN.items
CHAIR_NUMBERS = ("$40.00", "2", "$80.00")
# The lines of a description that ends at the end of the first page, and of one that fills the second page.
FULL_PAGE = ("Part\n" * 29).strip()
WHOLE_PAGE = ("More\n" * 47).strip()


def change_chair(*numbers: str, description: str = "Garden chair") -> ClassicInvoice:
    return replace(PLAIN, items=((description, *numbers), CUSHION))


def read_descriptions(invoice: ClassicInvoice) -> list[str | None]:
    items = read_complete(invoice).data.model_dump()["items"]
    return [item["description"] for item in items]


def test_columns_that_nearly_touch() -> None:
    changed = replace(
        PLAIN,
        items=(("Steel bolts, box of 100", "$18.75", "150", "$2,812.50"),),
        rows=(("SUBTOTAL", "$2,812.50"), ("(TAX RATE)", "0%"), ("TAX", "$0.00")),
        total=("INVOICE TOTAL", "$2,812.50"),
    )

    assert read_fields(changed)["items"] == [
        {"description": "Steel bolts, box of 100", "unit_cost": "18.75", "quantity": "150", "amount": "2812.50"},
    ]


@pytest.mark.parametrize(
    "changed",
    [
        change_chair(*CHAIR_NUMBERS, description="A very long description of a chair with"),
        change_chair("$40.00", "1,000,000,000,000,000", "$80.00"),
        change_chair("$40.00", "2", "$80,000,000,000.00"),
    ],
    ids=["description", "quantity", "amount"],
)
def test_text_across_the_edge_of_a_column(changed: ClassicInvoice) -> None:
    assert read_incomplete(changed).leftovers


@pytest.mark.parametrize(
    "price",
    ["$40", "$40.0", "40.00", "CHF 40.00", "$ 40.00", "$-40.00", "$40.00-", "$4 0.00", "$4O.00", "$.40", "$40,00"],
)
def test_unclear_unit_cost_is_a_leftover(price: str) -> None:
    assert list_leftovers(change_chair(price, "2", "$80.00")) == [price]


@pytest.mark.parametrize("quantity", ["2 pcs", "2 2", "2.", "1,00", "$2"])
def test_unclear_quantity_is_a_leftover(quantity: str) -> None:
    assert list_leftovers(change_chair("$40.00", quantity, "$80.00")) == [quantity]


def test_wrong_amount_causes_a_warning() -> None:
    answer = read_complete(change_chair("$40.00", "3", "$80.00"))

    assert "The amount of item 1 is not" in answer.warnings[-1].message


def test_number_in_two_lines() -> None:
    changed = change_chair("$40.00", "2", "$8\n0.00")

    assert read_fields(changed) == read_fields(change_chair(*CHAIR_NUMBERS))


@pytest.mark.parametrize(
    ("quantity", "amount"),
    [("2", "$80\n5.00"), ("2\n5", "$80.00")],
)
def test_two_lines_that_are_not_one_number(quantity: str, amount: str) -> None:
    printed = f"$40.00\n{quantity}\n{amount}".split("\n")
    leftovers = list_leftovers(change_chair("$40.00", quantity, amount))

    assert sorted(leftovers) == sorted(printed)


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("Garden\n\nchair", "Garden\nchair"),
        ("Garden\n\nchair\nin red", "Garden\nchair\nin red"),
        ("", None),
    ],
    ids=["empty line", "uneven", "nothing"],
)
def test_description(description: str, expected: str | None) -> None:
    changed = change_chair(*CHAIR_NUMBERS, description=description)

    assert read_descriptions(changed) == [expected, "Cushion"]


@pytest.mark.parametrize(
    "items",
    [
        (("Stray", "", "", ""), CHAIR, CUSHION),
        (CHAIR, ("Stray", "", "", ""), CUSHION),
        (CHAIR, None, ("Stray", "", "", ""), CUSHION),
        (CHAIR, None, CUSHION, ("Stray", "", "", "")),
    ],
    ids=["first", "between", "top of a page", "last"],
)
def test_line_without_numbers_is_a_leftover(items: tuple[tuple[str, ...] | None, ...]) -> None:
    changed = replace(PLAIN, items=items)

    assert list_leftovers(changed) == ["Stray"]


def test_repeated_header() -> None:
    changed = replace(PLAIN, items=(CHAIR, None, CUSHION))

    assert read_fields(changed) == read_fields(PLAIN)


@pytest.mark.parametrize(
    "parts",
    [(FULL_PAGE, "End"), (FULL_PAGE, "End\nof it"), (FULL_PAGE, WHOLE_PAGE, "End")],
    ids=["two pages", "two lines", "three pages"],
)
def test_item_that_is_taller_than_a_page(parts: tuple[str, ...]) -> None:
    changed = change_chair(*CHAIR_NUMBERS, description="\f".join(parts))

    assert read_descriptions(changed) == ["\n".join(parts), "Cushion"]


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("Garden\nchair\fStray", ["Garden", "chair", "Stray"]),
        (f"{FULL_PAGE}\f", FULL_PAGE.split("\n")),
    ],
    ids=["short page", "no rest"],
)
def test_item_that_is_broken_without_a_reason(description: str, expected: list[str]) -> None:
    changed = change_chair(*CHAIR_NUMBERS, description=description)

    assert list_leftovers(changed) == expected


@pytest.mark.parametrize(
    ("extra", "leftovers"),
    [
        ((252.7, 367.6, "Extra line", 10), ["Extra line"]),
        ((252.7, 347, "Half a line lower", 10), ["Garden chair", "Half a line lower", "with a red cover"]),
        (
            (440, 347.7, "1", 10),
            ["Garden chair", "$40.00", "1", "2", "$80.00", "with a red cover"],
        ),
    ],
    ids=["below", "between the lines", "beside a number"],
)
def test_text_in_the_table_is_a_leftover(extra: ExtraText, leftovers: list[str]) -> None:
    assert list_leftovers(replace(PLAIN, extra=(extra,))) == leftovers


@pytest.mark.parametrize(
    ("left", "number"),
    [(391.42, "$5.00"), (487.44, "5"), (516.98, "$5.00"), (511.42, "$12.50")],
    ids=["unit cost", "quantity", "amount", "amount of another item"],
)
# Above the first item, beside its first line, below its last one, and below all items.
@pytest.mark.parametrize("top", [325, 341, 367, 430])
def test_lone_number_is_no_item(left: float, number: str, top: float) -> None:
    changed = replace(PLAIN, extra=((left, top, number, 10),))
    partial = read_incomplete(changed)

    assert number in [leftover.text for leftover in partial.leftovers]
    items = partial.model_dump()["data"]["items"]
    assert len(items) <= len(PLAIN.items)


def test_text_over_the_description_is_a_leftover() -> None:
    extra = (300, 341, "Overprinted", 10)
    partial = read_incomplete(replace(PLAIN, extra=(extra,)))

    assert "Garden" not in str(partial.data)


@pytest.mark.parametrize(
    ("left", "text"),
    [(252.7, "Paid"), (522, "Paid"), (390, "7")],
)
def test_text_above_the_header_is_a_leftover(left: float, text: str) -> None:
    extra = (left, 292, text, 10)
    leftovers = list_leftovers(replace(PLAIN, extra=(extra,)))

    assert text in " ".join(leftovers)


def test_swapped_headers_are_leftovers() -> None:
    swapped = (("", "", "QTY/HR", "UNIT"), ("DESCRIPTION", "AMOUNT", "RATE", "COST"))
    partial = read_incomplete(replace(PLAIN, header=swapped))

    assert "items" not in partial.model_dump()["data"]
