"""Tests of the texts of Invoice / Hotmart: what belongs to a field, and what only stands near it."""

from typing import TYPE_CHECKING

import pytest
from checks import only
from hotmart import PLAIN, list_leftovers, read_complete, read_fields, read_incomplete, vary
from made_course_invoices import PAGE_BREAK

if TYPE_CHECKING:
    from made_course_invoices import CourseInvoice, ExtraText, MadeItem

LESSON, CLAY = PLAIN.items
NUMBER, TRANSACTION, *_ = PLAIN.numbers
PURCHASED, ISSUED = PLAIN.numbers[-2:]
TWICE = (NUMBER, ISSUED, ISSUED)
SWAPPED = (NUMBER, ISSUED, PURCHASED)
DUE_DATE = ("Due Date", "23/05/2031")
NOTE, HELP = PLAIN.small
# Too far below the note.
LOW_HELP = (30, HELP[1])
SOME_LABELS = ("Bill To Sam", "Issue Date 5", "Subtotal 5", "E-Mail: a", "Amount is paid in full")
# As wide as the column of the numbers of the document.
LONG_NUMBER = "0123456789012345"
# As wide as the small print.
WIDE = "W" * 67
PRINTED_ON = (12, 20, "27/12/2026, 10:15", 8)
PAGE_TITLE = (240, 20, "Invoice T-501", 8)
PRINTED_FROM = (12, 830, "https://sale.example/print", 8)
PAGE_NUMBER = (570, 830, "{number}/{count}", 8)


def test_long_values_continue_on_the_next_line() -> None:
    numbers = (("Invoice #", LONG_NUMBER, "67"), TRANSACTION, ("Statement Descriptor", "MAPLE LESSONS", "ONLINE"))
    fields = read_fields(vary(numbers=numbers))

    assert fields["invoice_number"] == f"{LONG_NUMBER}\n67"
    assert fields["statement_descriptor"] == "MAPLE LESSONS\nONLINE"


def test_long_small_print() -> None:
    small = ((41.25, "*"), (17.25, WIDE), (17.25, "end"), HELP)
    fields = read_fields(vary(small=small))

    assert fields["tax_note"] == f"{WIDE}\nend"


@pytest.mark.parametrize(
    ("changed", "leftovers"),
    [
        (vary(title="Credit Note"), ["Credit Note"]),
        (vary(title="Receipt"), ["Receipt"]),
        (vary(numbers=(NUMBER, DUE_DATE)), [*NUMBER, *DUE_DATE]),
        (vary(numbers=TWICE), [text for row in TWICE for text in row]),
        (vary(numbers=SWAPPED), [text for row in SWAPPED for text in row]),
        (vary(numbers=(TRANSACTION, ISSUED)), [*TRANSACTION, *ISSUED]),
        (vary(numbers=(("Invoice #", "Issue Date"),)), ["Invoice #", "Issue Date"]),
        (vary(numbers=(("Invoice #", "T-501", "5"),)), ["5"]),
        (vary(numbers=(NUMBER, ("Purchase date", "23/05/2031", "5"))), ["5"]),
        (vary(seller=("Maple", "VAT# QQ1", "More")), ["Maple", "VAT# QQ1", "More"]),
        (vary(seller=("Maple", "VAT# QQ1", "VAT# QQ2")), ["Maple", "VAT# QQ1", "VAT# QQ2"]),
        (vary(seller=("Maple", "VAT#")), ["Maple", "VAT#"]),
        (vary(seller=("Maple", "Hut.issue date 17")), ["Maple", "Hut.issue date 17"]),
        (vary(seller=("Maple", "Hut.VAT# 17")), ["Maple", "Hut.VAT# 17"]),
        (vary(seller=("Maple", "8 Lane       Paid")), ["Paid"]),
        (vary(buyer=("Sam", "VAT Nowhere 5")), ["Sam", "VAT Nowhere 5"]),
        (vary(buyer=("Sam", "VAT ST 5")), ["Sam", "VAT ST 5"]),
        (vary(buyer=("Sam", "E-Mail: call us")), ["Sam", "E-Mail: call us"]),
        (
            vary(buyer=("Sam", "VAT QQ 123456", "E-Mail: a@b.example")),
            ["Sam", "VAT QQ 123456", "E-Mail: a@b.example"],
        ),
        (vary(buyer=("Sam", "VAT QQ 123456", "5")), ["Sam", "VAT QQ 123456", "5"]),
        (vary(small=(NOTE, (21.75, "Pay in ten days at pay.example.com"))), ["Pay in ten days at pay.example.com"]),
        (vary(small=(NOTE, LOW_HELP)), [HELP[1]]),
        (vary(small=(NOTE, (17.25, "Pay soon"))), ["Pay soon"]),
        (vary(small=(*PLAIN.small, (17.25, "Pay soon"))), ["Pay soon"]),
        (vary(small=(HELP,)), ["*", HELP[1]]),
        (vary(small=((41.25, HELP[1]),)), ["*"]),
        (vary(small=((41.25, "* Issue Date 5"),)), ["*", "* Issue Date 5"]),
        (vary(small=((41.25, "*"),)), ["*", "*"]),
        (vary(small=((41.25, "* Pretend      tax"),)), ["*", "* Pretend", "tax"]),
    ],
)
def test_what_is_not_certain_is_a_leftover(changed: CourseInvoice, leftovers: list[str]) -> None:
    assert list_leftovers(changed) == leftovers


@pytest.mark.parametrize(
    "printed",
    [
        "T-501 Due 5",
        "T-501 Paid",
        "T-501 88",
        "T-501 Order: 7",
        "T-501 VAT# 7",
        "T-501 PURCHASE DATE",
        "Fax: 23",
        "PAID",
        "23/05/2031",
        "2031-05-23",
        "23 May 2031",
    ],
)
@pytest.mark.parametrize("place", [0, 1])
def test_what_is_no_code_is_a_leftover(place: int, printed: str) -> None:
    rows = [NUMBER, TRANSACTION]
    rows[place] = (rows[place][0], printed)

    assert printed in list_leftovers(vary(numbers=tuple(rows)))


@pytest.mark.parametrize(
    "printed", ["MAPLE Order: 7", "MAPLE Issue Date", "MAPLE issue date 5", "MAPLE Subtotal", "Fax: 23"]
)
def test_label_in_the_descriptor_is_a_leftover(printed: str) -> None:
    numbers = (NUMBER, ("Statement Descriptor", printed))

    assert printed in list_leftovers(vary(numbers=numbers))


@pytest.mark.parametrize(
    "line",
    [
        "VAT# QQ1 Tax 5",
        "VAT# QQ1 88",
        "VAT# QQ1 Phone: 5",
        "VAT# QQ1 VAT# QQ2",
        "VAT# n/a",
        "8 Lane VAT# QQ1",
        "vat# QQ1",
        "VAT: 5",
    ],
)
def test_unclear_label_of_the_seller(line: str) -> None:
    assert list_leftovers(vary(seller=("Maple", line))) == ["Maple", line]


@pytest.mark.parametrize(
    "line",
    [
        "E-Mail: a@b.example Phone: 5",
        "E-Mail: a@b.example VAT QQ 123456",
        "VAT QQ 123456 5",
        "VAT QQ 123456 Phone: 5",
        "VAT QQ 123456 E-Mail: a@b.example",
        "VAT Phone: 5",
        "8 Lane E-Mail: a@b.example",
        "E-mail: a@b.example",
    ],
)
@pytest.mark.parametrize("above", [("Sam",), ("Sam", "E-Mail: s@b.example")])
def test_unclear_label_of_the_buyer(above: tuple[str, ...], line: str) -> None:
    buyer = (*above, line)

    assert list_leftovers(vary(buyer=buyer)) == list(buyer)


@pytest.mark.parametrize(
    ("name", "line"),
    [
        ("seller", "Tax ID: 55"),
        ("seller", "Phone:555"),
        ("seller", "VAT ID: 5"),
        ("seller", "2nd Tax ID: 5"),
        ("seller", "VAT 55"),
        ("seller", "Total 7"),
        ("buyer", "Tax ID: 55"),
        ("buyer", "SHIP TO: Bob"),
        ("buyer", "Hut Ltd. (Tax number: 5)"),
    ],
)
def test_possible_label_in_an_address_is_a_warning(name: str, line: str) -> None:
    printed = read_complete(vary(**{name: ("Maple", line, "Nowhere")}))
    warning = only(printed.warnings)

    assert printed.data.model_dump()[name] == f"Maple\n{line}\nNowhere"
    assert (warning.code, warning.text) == ("labelled_line_in_text", line)


@pytest.mark.parametrize("line", ["c/o: Bob", "Open 10:30", "https://maple.example"])
def test_colon_that_makes_no_label(line: str) -> None:
    assert not read_complete(vary(seller=("Maple", line))).warnings


@pytest.mark.parametrize(
    "note",
    ["* Pretend tax Issue Date 5", "* Due: 5", "* Pretend tax Phone: 5", "* Pretend tax subtotal 5"],
)
def test_label_in_the_note_is_a_leftover(note: str) -> None:
    assert note in list_leftovers(vary(small=((41.25, note), HELP)))


@pytest.mark.parametrize("address", ["5.00", "maple.5", "help.maple.example.com:5", "help@maple.example"])
def test_unclear_web_address_is_a_leftover(address: str) -> None:
    line = f"If you have any questions, access our Help Center {address}"

    assert line in list_leftovers(vary(small=(NOTE, (21.75, line))))


@pytest.mark.parametrize("line", ["Online", "Due: 5", "5"])
def test_text_below_a_page_that_is_not_full(line: str) -> None:
    description = ("Pottery lesson", f"{PAGE_BREAK}{line}")
    item: MadeItem = ("1", description, *LESSON[2:])

    assert line in list_leftovers(vary(items=(item, CLAY)))


@pytest.mark.parametrize("repeats_header", [True, False])
@pytest.mark.parametrize("place", [0, 1], ids=["note", "help"])
def test_small_print_below_a_page_that_is_not_full(place: int, *, repeats_header: bool) -> None:
    small = list(PLAIN.small)
    distance, text = small[place]
    small[place] = (distance, f"{PAGE_BREAK}{text}")

    assert text in list_leftovers(vary(small=tuple(small), repeats_header=repeats_header))


@pytest.mark.parametrize("wording", ["Ship To", "Sold By"])
def test_other_label_of_the_buyer(wording: str) -> None:
    partial = read_incomplete(vary(buyer_label=wording))

    assert "buyer" not in partial.data
    assert partial.leftovers[0].text == f"{wording} Sam Placeholder"


@pytest.mark.parametrize("line", SOME_LABELS)
@pytest.mark.parametrize("name", ["seller", "buyer"])
def test_label_in_an_address_is_a_leftover(name: str, line: str) -> None:
    changed = vary(**{name: ("Sam", line, "Nowhere")})

    assert line in list_leftovers(changed)


@pytest.mark.parametrize("line", SOME_LABELS)
def test_label_in_a_description_is_a_leftover(line: str) -> None:
    item: MadeItem = ("1", ("Pottery lesson", line), *LESSON[2:])

    assert line in list_leftovers(vary(items=(item, CLAY)))


@pytest.mark.parametrize(
    "extra",
    [
        (190, 89.25, "Paid", 12),
        (330, 89.25, "Paid", 10),
        (520, 89.25, "Paid", 12),
        (464.2, 200, "Paid", 12),
        (262.2, 200, "Paid", 10),
        (20, 180, "Paid", 12),
        (20, 89, "Paid", 12),
        (72, 118, "Paid", 6),
        (68.3, 320, "Paid", 12),
        (200, 244.5, "Paid", 12),
        (310, 354.75, "5", 11),
        (315.5, 370.5, "5", 11),
        (400.5, 370.5, "5", 11),
        (543.5, 370.5, "5", 11),
        (26.2, 370.5, "5", 11),
        (240, 354.75, "Paid", 11),
        (207, 354.75, "5", 6),
        (501.2, 88, "5", 8.5),
        (26.9, 128, "5", 8.5),
        (493.6, 110, "Paid", 10),
        (147, 405, "Paid", 11),
        (543.5, 438, "5", 11),
        (300, 427, "Paid", 11),
        (300, 700, "Paid", 8.5),
        (35, 700, "Paid", 8.5),
        (35, 536, "Paid", 8.5),
    ],
)
def test_stray_text_is_a_leftover(extra: ExtraText) -> None:
    leftovers = list_leftovers(vary(extra=(extra,)))

    assert extra[2] in " ".join(leftovers)


def test_stray_text_on_a_later_page_is_a_leftover() -> None:
    description = ("Pottery lesson", f"{PAGE_BREAK}Online")
    item: MadeItem = ("1", description, *LESSON[2:])
    extra = (26.2, 64.5, "5", 11)
    changed = vary(items=(item, CLAY), late_extra=(extra,), table_top=755)

    assert "5" in " ".join(list_leftovers(changed))


@pytest.mark.parametrize("scale", [1, 0.9])
@pytest.mark.parametrize("page_break", ["", PAGE_BREAK], ids=["one page", "two pages"])
def test_browser_lines_in_the_margin(page_break: str, scale: float) -> None:
    items = (LESSON, (f"{page_break}2", *CLAY[1:]))
    added = (PRINTED_ON, PAGE_TITLE, PRINTED_FROM, PAGE_NUMBER)
    printed = read_complete(vary(items=items, added=added, scale=scale))

    assert [part.name for part in printed.variable_texts] == ["browser_header", "browser_footer"]
    assert printed.data == read_complete(PLAIN).data


def test_browser_lines_at_the_edge_of_the_text() -> None:
    header = (24, *PRINTED_ON[1:])
    footer = (24, *PRINTED_FROM[1:])
    leftovers = list_leftovers(vary(added=(header, PAGE_TITLE, footer, PAGE_NUMBER)))

    assert leftovers == ["27/12/2026, 10:15", "Invoice T-501", "https://sale.example/print", "1/1"]
