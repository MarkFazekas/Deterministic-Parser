"""Checks Invoice / Netfone in a known and in an unknown language, and what stands above the table."""

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, UnknownLayout
from made_netfone import MadeBill, make_bill
from netfone import (
    BOTH,
    FOREIGN,
    PLAIN,
    USUAL,
    exchange,
    find_messages,
    list_fields,
    list_leftovers,
    list_warnings,
    put,
    read_complete,
    read_fields,
    read_incomplete,
    read_messages,
    vary,
)

UNKNOWN_LABELS = (
    *("Client code:", "Handed over", "Thing", "Bargain", "Line:"),
    *("together", "Evened", "Left to settle:"),
)
LABELS = ((1, 2), (2, 3), (0, 5))
HEADERS = (
    (1, 2),
    (3, 4),
    (4, 6),
    (4, 5),
)
OTHER_NUMBERS = ("72031/000501", "2031A/000501", "2031PAID/000501", "2031/0005017", "X2031/000501")


def test_foreign_is_read_the_same() -> None:
    known = read_fields(PLAIN)
    foreign = read_fields(FOREIGN)
    others = {"title", "kind", "total_in_words", "footnote"}

    assert others <= set(known)
    for name in set(known) - others:
        assert foreign[name] == known[name]


def test_foreign_labels_are_reported() -> None:
    answer = read_complete(FOREIGN)
    messages = find_messages(answer, "unknown_label")

    assert {warning.code for warning in answer.warnings} == set(USUAL)
    expected = [f'"{label}" is not a known wording' for label in UNKNOWN_LABELS]
    assert all(words in messages for words in expected)


@BOTH
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_order_in_file_changes_nothing(bill: MadeBill, seed: int) -> None:
    broken = vary(bill, breaks=(7,))
    pdf = make_bill(broken, seed=seed)

    shuffled = parse_as(Complete, pdf, SHIPPED_LIBRARY)

    assert list_fields(shuffled) == read_fields(broken)


@pytest.mark.parametrize("places", LABELS)
def test_exchanged_labels_are_left(places: tuple[int, int]) -> None:
    left = list_leftovers(exchange(PLAIN, "terms", places))
    labels = {PLAIN.terms[place] for place in places}

    assert labels <= set(left)


@pytest.mark.parametrize("places", HEADERS)
def test_exchanged_headers_leave_the_table(places: tuple[int, int]) -> None:
    answer = read_incomplete(exchange(PLAIN, "header", places))

    assert "items" not in list_fields(answer)


@BOTH
def test_currency_on_a_line_of_its_own(bill: MadeBill) -> None:
    label = bill.header[6].replace(" (", "|(")

    assert read_fields(put(bill, "header", 6, label)) == read_fields(bill)


def test_unknown_label_in_a_known_language_is_left() -> None:
    assert "Handed over" in list_leftovers(put(PLAIN, "terms", 1, "Handed over"))


@BOTH
def test_due_date_before_the_invoice(bill: MadeBill) -> None:
    exchanged = exchange(bill, "term_values", (2, 3))

    assert list_warnings(exchanged) == ["dates_doubtful"]


@BOTH
def test_customer_number_has_to_be_repeated(bill: MadeBill) -> None:
    other = bill.customer.replace("501", "502")

    assert list_leftovers(vary(bill, customer=other)) == [other]


@BOTH
@pytest.mark.parametrize("number", OTHER_NUMBERS)
def test_something_touches_the_invoice_number(bill: MadeBill, number: str) -> None:
    touched = put(bill, "term_values", 5, number)

    assert list_warnings(touched) == ["unusual_number"]


def test_empty_cells_are_reported() -> None:
    bill = vary(term_values=("700501", "", "", "", "", ""))
    message = read_messages(bill, "part_missing")

    assert "date of supply, invoice date, payment due, payment method, invoice number" in message


def test_long_payment_method() -> None:
    lines = "Standing order at the|Pretend Bank"
    fields = read_fields(put(PLAIN, "term_values", 4, lines))

    assert fields["payment_method"] == lines.replace("|", "\n")


def test_other_text_in_a_cell_is_left() -> None:
    assert "Paid" in list_leftovers(put(PLAIN, "term_values", 4, "Cash|Paid"))


@BOTH
def test_unknown_title(bill: MadeBill) -> None:
    answer = read_complete(vary(bill, title="CREDIT NOTE"))

    assert "kind" not in list_fields(answer)
    assert "CREDIT NOTE" in find_messages(answer, "unknown_kind")


def test_missing_title_is_reported() -> None:
    assert list_warnings(vary(title="")) == ["part_missing"]


@pytest.mark.parametrize("place", [0, 3, 6])
def test_layout_needs_all_columns(place: int) -> None:
    pdf = make_bill(put(PLAIN, "header", place, ""))

    parse_as(UnknownLayout, pdf, SHIPPED_LIBRARY)


def test_layout_needs_the_page_number() -> None:
    pdf = make_bill(vary(copy_note="Original copy"))

    parse_as(UnknownLayout, pdf, SHIPPED_LIBRARY)
