"""Tests of page breaks, and of the lines that a browser adds, for Invoice / Exotic India."""

from itertools import repeat

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from exotic_india import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_web_orders import PAGE_BREAK, MadeItem, MadeOrder, make_order

# On a page that is almost full: the items end near its lower edge.
FILLING: MadeItem = (("ZZ0: Clay",), "EUR 1.00", ("Quantity: 1",))
NAMES = ("ZZ1: Clay", "ZZ2: Clay", "ZZ3: Clay")
ROWS = (*NAMES, "Adjustments (Coupon)", "Order Total", "EXPORTER ADDRESS")
HEADER = (24, 15, "8/3/31, 9:15 PM", 8)
SHORT_HEADER_TITLE = (290, 15, "Invoice", 8)
FOOTER = (24, 820, "https://shop.example/print", 8)


def number_page(number: int, count: int) -> tuple[float, float, str, float]:
    return 550, 820, f"{number}/{count}", 8


def make_long(broken: int) -> MadeOrder:
    """Makes an invoice in which one of the rows, or the addresses, starts a new page."""
    rows = list(ROWS)
    rows[broken] = f"{PAGE_BREAK}{rows[broken]}"
    *names, adjustment, total, label = rows
    items = [((name,), *FILLING[1:]) for name in names]
    return vary(
        items=tuple(items),
        totals=((adjustment, "(-)EUR 1"), (total, "EUR 2")),
        labels=(label, "BILLING ADDRESS"),
    )


@pytest.mark.parametrize("broken", range(len(ROWS)))
def test_every_row_can_start_a_page(broken: int) -> None:
    fields = read_fields(make_long(broken))

    assert [item["name"] for item in fields["items"]] == list(NAMES)  # type: ignore[attr-defined]
    assert (fields["adjustment"], fields["total"]) == ("-1", "2")
    assert fields["billing_address"] == "Sam Placeholder\n31 Pretend Road"


def fill_page(count: int, last: MadeItem) -> MadeOrder:
    """Makes an invoice whose last item goes on on the second page."""
    items = (*repeat(FILLING, count), last)
    total = f"EUR {len(items)}"
    return vary(items=items, totals=(("Order Total", total),))


def test_item_that_is_broken_on_a_full_page() -> None:
    details = ("One", "Two", f"{PAGE_BREAK}Quantity: 1")
    fields = read_fields(fill_page(6, (("ZZ9: Tile",), "EUR 1.00", details)))

    assert fields["items"][-1] == {  # type: ignore[index]
        "name": "ZZ9: Tile",
        "details": "One\nTwo",
        "quantity": "1",
        "amount": "1.00",
    }


def test_item_that_is_broken_although_there_was_space() -> None:
    details = ("One", f"{PAGE_BREAK}Quantity: 1")

    assert "Quantity: 1" in list_leftovers(fill_page(1, (("ZZ9: Tile",), "EUR 1.00", details)))


@pytest.mark.parametrize("line", ["5", "Paid"])
def test_text_at_the_top_of_a_page_is_a_leftover(line: str) -> None:
    extra = (95.5, 28.5, line, 9)
    order = vary(labels=(f"{PAGE_BREAK}EXPORTER ADDRESS", "BILLING ADDRESS"), late_extra=(extra,))

    assert line in list_leftovers(order)


def test_address_that_goes_on_although_there_was_space() -> None:
    order = vary(billing=("Sam Placeholder", f"{PAGE_BREAK}Nowhere"))

    assert list_leftovers(order) == ["Nowhere"]


def test_address_that_goes_on_on_the_next_page() -> None:
    items = tuple(repeat(FILLING, 5))
    billing = ("Sam Placeholder", f"{PAGE_BREAK}Nowhere")
    totals = (("Order Total", "EUR 5"),)
    order = vary(items=items, totals=totals, exporter=(), billing=billing)

    assert read_fields(order)["billing_address"] == "Sam Placeholder\nNowhere"


def test_lines_of_a_browser() -> None:
    printed = (HEADER, SHORT_HEADER_TITLE, FOOTER, number_page(1, 1))
    answer = read_complete(vary(extra=printed))

    names = [text.name for text in answer.variable_texts]
    assert names == ["browser_header", "browser_footer", "message"]
    assert read_fields(vary(extra=printed)) == read_fields(PLAIN)


def test_wrong_page_number_is_a_leftover() -> None:
    printed = (HEADER, SHORT_HEADER_TITLE, FOOTER, number_page(1, 3))

    assert "1/3" in list_leftovers(vary(extra=printed))


@pytest.mark.parametrize("scale", [b"0.8 0 0 0.8 59.6 168.4 cm ", b"1.1 0 0 1.1 -29.8 -84.2 cm "])
def test_other_scale(scale: bytes) -> None:
    answer = parse_as(Complete, make_order(make_long(5), scale), SHIPPED_LIBRARY)

    assert answer.data == read_complete(make_long(5)).data


def test_missing_last_page_is_a_warning() -> None:
    order = vary(labels=("", ""), exporter=(), billing=())

    assert list_warnings(order) == ["part_missing"]
