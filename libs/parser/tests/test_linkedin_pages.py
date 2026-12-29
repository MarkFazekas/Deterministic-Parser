"""Tests how the schema Invoice / LinkedIn reads invoices with several pages."""

from typing import TYPE_CHECKING

import pytest
from linkedin import PLAIN, list_leftovers, list_warnings, make_items, read_fields, vary, vary_item

if TYPE_CHECKING:
    from made_linkedin import Lines

TITLE, ADDRESS, VAT = PLAIN.title, PLAIN.address, PLAIN.vat


@pytest.mark.parametrize("count", range(24))
def test_page_break_before_each_row(count: int) -> None:
    """The break moves through the last item, the discount and the totals."""
    items = (*make_items(count), *PLAIN.items)
    changed = vary(items=items)
    read_items = read_fields(changed)["items"]
    names = [item.name[0] for item in items]

    # The discount is not among the items.
    assert [item["name"] for item in read_items] == names[:-1]
    assert not list_warnings(changed)


@pytest.mark.parametrize("count", [8, 15, 20, 45])
def test_row_that_is_broken_over_pages(count: int) -> None:
    """Its numbers stand beside its first line."""
    long = make_items(1, count)[0]
    changed = vary(items=(long, *PLAIN.items))

    first, *others = read_fields(changed)["items"]

    assert first["details"] == "\n".join(long.details)
    assert len(others) == 2
    assert not list_warnings(changed)


@pytest.mark.parametrize("page", [1, 2])
@pytest.mark.parametrize(
    ("frame", "left"),
    [
        ((("Tax Invoice from Oak Test Ltd.",), ADDRESS, VAT), "Oak"),
        ((TITLE, ("Maple Test Ltd., 6 Invented Square, Nowhere",), VAT), "Square"),
        ((TITLE, ADDRESS, ("VAT: ZZ00501",)), "VAT"),
        ((("Tax Invoice",), ADDRESS, VAT), "Tax Invoice"),
        ((TITLE, (*ADDRESS, "Paid"), VAT), "Paid"),
    ],
)
def test_page_with_another_frame(page: int, frame: tuple[Lines, Lines, Lines], left: str) -> None:
    leftovers = " ".join(list_leftovers(vary(other_frames={page: frame})))

    assert left in leftovers or "Maple" in leftovers


@pytest.mark.parametrize("part", [1, 2])
def test_page_without_a_part_of_the_footer(part: int) -> None:
    frame = [TITLE, ADDRESS, VAT]
    frame[part] = ()

    changed = vary(other_frames={2: tuple(frame)})

    assert list_warnings(changed) == ["repeated_text_missing"]


@pytest.mark.parametrize("wording", ["Page {page} of 7", "Page 1 of {count}", "{page} / {count}", "Page {page}"])
def test_page_number_that_is_not_that_of_the_page(wording: str) -> None:
    assert "Summary" in list_leftovers(vary(page_number=wording))


def test_text_at_the_top_of_a_page_after_one_with_room() -> None:
    changed = vary(items=(*make_items(12), *PLAIN.items))
    # Here the rest of a broken row would start.
    late = (2, 70, 112.5, "Late text", 12)

    assert "Late text" in list_leftovers(vary(changed, extra=(late,)))


def test_name_that_is_broken_over_lines() -> None:
    name = ("Bakery Workshop for people who like fresh", "bread")

    items = read_fields(vary_item(0, name=name))["items"]

    assert items[0]["name"] == "\n".join(name)
