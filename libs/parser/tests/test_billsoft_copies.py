"""Tests of Invoice / Billsoft: a file holds the document several times, and each copy can have several pages."""

from typing import TYPE_CHECKING

import pytest
from billsoft import (
    BOTH,
    MANY,
    PLAIN,
    change,
    find_messages,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    read_pages,
    vary,
    with_cells,
    with_many_items,
)
from deterministic_parser import Complete, Incomplete

if TYPE_CHECKING:
    from made_billsoft import MadeInvoice

DIFFERENT = "copies_differ"
MISSING = "part_missing"
PAGES = "pages_doubtful"
# With so many items, the summary has no room below them.
FULL_PAGE = 18


def _list_codes(answer: Incomplete) -> list[str]:
    """Lists the warnings about pages and copies."""
    return [warning.code for warning in answer.warnings if warning.code in {PAGES, MISSING}]


@BOTH
def test_equal_copies_come_back_once(invoice: MadeInvoice) -> None:
    fields = read_fields(invoice)

    assert fields["copy_count"] == len(invoice.copies)
    assert len(fields["items"]) == len(invoice.items)
    assert not list_warnings(invoice)


@BOTH
def test_second_page_is_no_copy(invoice: MadeInvoice) -> None:
    changed = with_many_items(invoice)

    assert [item["name"] for item in read_fields(changed)["items"]] == [
        f"Kettle number {number}" for number in range(1, MANY + 1)
    ]
    assert not list_warnings(changed)


@BOTH
def test_one_amount_differs(invoice: MadeInvoice) -> None:
    answer = read_incomplete(invoice, with_cells(invoice, {6: "4 051 Ft"}))

    assert "4 051 Ft" in {leftover.text for leftover in answer.leftovers}
    assert find_messages(answer, DIFFERENT) == (
        'Page 1 of copy 2 is not the same as that of copy 1: it has "4 051 Ft" instead of "4 050 Ft".'
    )


@BOTH
def test_amount_differs_on_second_page(invoice: MadeInvoice) -> None:
    many = with_many_items(invoice)
    other = with_cells(many, {6: "121 Ft"}, MANY - 1)
    answer = read_incomplete(many, other)

    assert "Page 2 of copy 2" in find_messages(answer, DIFFERENT)


@BOTH
def test_text_in_one_copy_only(invoice: MadeInvoice) -> None:
    stamped = vary(invoice, extra=((1, 300, 600, "PAID", 7.85),))

    assert 'it has "PAID" instead of nothing' in find_messages(read_incomplete(invoice, stamped), DIFFERENT)
    assert 'it has nothing instead of "PAID"' in find_messages(read_incomplete(stamped, invoice), DIFFERENT)


@BOTH
def test_text_at_another_place_in_one_copy(invoice: MadeInvoice) -> None:
    """The same amount in another column is another document."""
    here = vary(invoice, extra=((1, 300, 600, "PAID", 7.85),))
    there = vary(invoice, extra=((1, 340, 600, "PAID", 7.85),))

    assert find_messages(read_incomplete(here, there), DIFFERENT)


@BOTH
def test_every_text_is_compared(invoice: MadeInvoice) -> None:
    others = (
        vary(invoice, title="Kettle paper"),
        vary(invoice, buyer_names=("Sam Placeholders",)),
        vary(invoice, term_cells=change(invoice.term_cells, {3: "2031-05-22"})),
        vary(invoice, header=change(invoice.header, {0: "Weight"})),
        vary(invoice, items=invoice.items[:1]),
        vary(invoice, payable=invoice.payable.replace("880", "881")),
        vary(invoice, number="CK/2031-000018"),
        vary(invoice, program_note="Made for another test"),
    )
    for other in others:
        assert find_messages(read_incomplete(invoice, other), DIFFERENT)


@pytest.mark.parametrize("copy", [1, 2])
@BOTH
def test_only_one_copy(invoice: MadeInvoice, copy: int) -> None:
    """The copy that is there is a whole document, so nothing of it is lost."""
    answer = read_pages(Complete, invoice, str(copy))

    assert find_messages(answer, MISSING) == (
        f"The document says that it has 2 copies, but the file only has these: {copy}."
    )


@pytest.mark.parametrize("order", ["21", "11", "112", "122"])
@BOTH
def test_one_page_each_in_another_order(invoice: MadeInvoice, order: str) -> None:
    answer = read_pages(Incomplete, invoice, order)

    assert "1 / 1" in {leftover.text for leftover in answer.leftovers}
    assert _list_codes(answer) == [PAGES]


@pytest.mark.parametrize(
    "order",
    [
        *("1", "2", "13", "24", "123", "124", "134", "234"),
        *("2134", "1243", "1324", "3412", "1432", "11234", "12234", "1212", "12344"),
    ],
)
@BOTH
def test_pages_missing_doubled_or_swapped(invoice: MadeInvoice, order: str) -> None:
    answer = read_pages(Incomplete, with_many_items(invoice), order)

    assert answer.leftovers
    assert _list_codes(answer) == [PAGES]


def test_message_names_the_pages_in_the_file() -> None:
    answer = read_pages(Incomplete, with_many_items(PLAIN), "1432")

    assert find_messages(answer, PAGES).endswith(
        "In the file they are: copy 1 page 1, copy 2 page 2, copy 2 page 1, copy 1 page 2."
    )


@BOTH
def test_summary_alone_on_the_last_page(invoice: MadeInvoice) -> None:
    """That page has no header for the items."""
    changed = with_many_items(invoice, FULL_PAGE)

    assert len(read_fields(changed)["items"]) == FULL_PAGE
    assert not list_warnings(changed)


@BOTH
def test_summary_alone_without_values_above(invoice: MadeInvoice) -> None:
    changed = with_many_items(invoice, FULL_PAGE)
    no_values = tuple("" for _ in changed.term_cells)
    empty = vary(changed, term_cells=no_values, number="")

    assert len(read_fields(empty)["items"]) == FULL_PAGE


@pytest.mark.parametrize("order", ["2", "24", "21", "13"])
@BOTH
def test_summary_without_its_items(invoice: MadeInvoice, order: str) -> None:
    assert read_pages(Incomplete, with_many_items(invoice, FULL_PAGE), order).leftovers


@pytest.mark.parametrize("order", ["12", "34"])
@BOTH
def test_only_one_copy_with_two_pages(invoice: MadeInvoice, order: str) -> None:
    answer = read_pages(Complete, with_many_items(invoice), order)

    assert find_messages(answer, MISSING)


@BOTH
def test_copy_without_its_note(invoice: MadeInvoice) -> None:
    assert find_messages(read_complete(vary(invoice, copy_note="")), MISSING)


@BOTH
def test_note_on_the_first_copy(invoice: MadeInvoice) -> None:
    """The first copy has none, so there it says something else."""
    note = (1, 220, 46.6, "This one is cancelled", 7.85)

    assert "This one is cancelled" in list_leftovers(vary(invoice, extra=(note,)), invoice)
