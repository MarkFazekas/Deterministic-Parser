"""Checks Invoice / Libristo in a known and in an unknown language, and what the title and the lines below it say."""

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, UnknownLayout
from libristo import (
    ALWAYS_FOREIGN,
    BOTH,
    FOREIGN,
    ORDER,
    PLAIN,
    find_messages,
    list_fields,
    list_leftovers,
    list_warnings,
    put,
    read_complete,
    read_fields,
    vary,
    with_stray,
)
from made_libristo import MadeSale, make_sale

UNKNOWN_LABELS = (
    *("Wish:", "Written:", "Handed over:", "From:", "Payer:", "Goes to:", "Firm mark:", "Fiscal:"),
    *("Goods", "Count", "Porterage", "Bargain", "Evened", "Settled before", "Left to settle", "Come again!"),
)
ONLY_IN_INVOICES = frozenset(
    ("invoice_number", "supply_date", "vat_rates", "tax_note", "paid", "amount_due", "exchange_rate")
)
STRAYS = ((300, 200), (171.1, 60), (44, 270))
LOWER_STRAYS = ((300, 420), (44, 450), (44, 740))


def test_foreign_is_read_the_same() -> None:
    known = read_fields(PLAIN)
    foreign = read_fields(FOREIGN)

    assert known["kind"] == "invoice"
    assert foreign["title"] == "Bill"
    for name in ("title", "kind", "invoice_number"):
        known.pop(name)
    foreign.pop("title")
    assert foreign == known


def test_foreign_labels_are_reported() -> None:
    answer = read_complete(FOREIGN)
    messages = find_messages(answer, "unknown_label")

    assert {warning.code for warning in answer.warnings} == ALWAYS_FOREIGN
    expected = [f'"{label}" is not a known wording' for label in UNKNOWN_LABELS]
    assert all(words in messages for words in expected)


@BOTH
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_order_in_file_changes_nothing(sale: MadeSale, seed: int) -> None:
    shuffled = parse_as(Complete, make_sale(sale, seed=seed), SHIPPED_LIBRARY)

    assert list_fields(shuffled) == read_fields(sale)


def test_order_has_no_parts_of_an_invoice() -> None:
    fields = read_fields(ORDER)

    assert list_warnings(ORDER) == []
    assert fields["kind"] == "order"
    assert fields["order_number"] == fields["number"]
    assert not ONLY_IN_INVOICES & fields.keys()


def test_order_with_an_amount_to_pay() -> None:
    order = vary(ORDER, paid=PLAIN.paid, due=PLAIN.due)

    assert list_warnings(order) == ["contradictory_kind"]


@pytest.mark.parametrize("title", ["Credit note", "Cancelled invoice", "Delivery note"])
def test_unknown_title_has_no_kind(title: str) -> None:
    sale = vary(title=title)
    fields = read_fields(sale)

    assert list_warnings(sale) == ["unknown_kind"]
    assert fields["title"] == title
    assert "kind" not in fields
    assert "invoice_number" not in fields


@pytest.mark.parametrize("title", ["Supplier:", "Total price", "Invoice 7"])
def test_no_title(title: str) -> None:
    assert title in list_leftovers(vary(title=title))


@pytest.mark.parametrize("name", ["title", "thanks"])
def test_other_layout(name: str) -> None:
    parse_as(UnknownLayout, make_sale(vary(**{name: ""})), SHIPPED_LIBRARY)


@pytest.mark.parametrize(
    ("name", "known", "other"),
    [
        ("order_number", "Order number:", "Customer number:"),
        ("issue_date", "Date of issue:", "Due date:"),
        ("supply_date", "Date of supply:", "Date of issue:"),
    ],
)
def test_other_label_in_a_known_language(name: str, known: str, other: str) -> None:
    printed = getattr(PLAIN, name).replace(known, other)

    assert printed in list_leftovers(vary(**{name: printed}))


@pytest.mark.parametrize("name", ["order_number", "issue_date", "supply_date"])
@pytest.mark.parametrize("more", [" 7", " Paid", " Tax no.: 7"])
@BOTH
def test_something_behind_a_value(sale: MadeSale, name: str, more: str) -> None:
    printed = getattr(sale, name) + more
    left = list_leftovers(vary(sale, **{name: printed}))

    assert any(text.endswith(more) for text in left)


@pytest.mark.parametrize("date", ["2031.13.08", "2031.02.30", "08.05.2031", "2031-05-08", "2031.5.8"])
def test_other_date_is_left(date: str) -> None:
    printed = PLAIN.issue_date.replace("2031.05.08", date)

    assert date in list_leftovers(vary(issue_date=printed))


@pytest.mark.parametrize("number", ["#481000481PAID", "#A481000481", "#48100048100"])
def test_something_touches_the_number(number: str) -> None:
    assert list_warnings(vary(number=number)) == ["unusual_number"]


@pytest.mark.parametrize("number", ["481000481", "#Paid", "#481000481 7", "#2031.05.08"])
def test_other_number_is_left(number: str) -> None:
    assert number in list_leftovers(vary(number=number))


@pytest.mark.parametrize("place", STRAYS + LOWER_STRAYS)
@BOTH
def test_stray_text_is_left(sale: MadeSale, place: tuple[float, float]) -> None:
    left, top = place

    assert "7" in list_leftovers(with_stray(sale, left, top, "7"))


def test_unknown_label_in_a_known_language() -> None:
    assert "Handed over: 2031.05.08" in list_leftovers(vary(supply_date="Handed over: 2031.05.08"))


def test_known_label_makes_a_document_known() -> None:
    assert "From:" in list_leftovers(put(FOREIGN, "due", 0, "Amount to pay"))
