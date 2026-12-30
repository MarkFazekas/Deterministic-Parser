"""Tests of the items, the comment and the pages of billzone."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from billzone import (
    FOREIGN_WORDS,
    GNOME,
    PLAIN,
    change,
    change_cell,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_row,
)
from checks import list_words
from deterministic_parser.schemas.invoice.billzone.v0001.labels import CUSTOMER_CODE, DUE_DATE, INVOICE_NUMBER, PAYMENT
from made_billzone import PAGE_BREAK, STAKE, TABLE, USUAL, MadeRow, Words

if TYPE_CHECKING:
    from deterministic_parser.schema import Label

RATE = 4
WRONG_NUMBERS = ("", "Paid 7", "7 7", "-7.00", "$7.00", "7.00 EUR", ".50", "7,00", "1.234,00")
WRONG_RATES = ("G1", "(G1)", "20", "20% G1", "20% (g1)", "20% (G1) 7", "20% (Paid)", "120%")
# The place of the page break, and the comment.
BREAKS = (
    (0, ()),
    (1, ()),
    (2, ()),
    (0, ("One.",)),
    (1, ("One.",)),
)
COMMENTS = (
    ("One.",),
    ("One.", "Two."),
    ("One.", "", "Two."),
    ("Period: 7 - 17", "See you soon"),
)
LONG_NAME = ("Garden gnome with a red hat, a lantern in its left hand and a", "fishing rod")


def test_items_are_read() -> None:
    first, second = read_fields(PLAIN)["items"]

    assert first == {
        "name": "Garden gnome",
        "quantity": "2",
        "unit": "pcs",
        "unit_price": "1370.00",
        "net": "2740.00",
        "vat_rate": "20",
        "vat_code": "G1",
        "vat": "548.00",
        "gross": "3288.00",
    }
    assert second["name"] == "Wooden stake"


def test_long_name_has_several_lines() -> None:
    first, second = read_fields(vary_row(name=LONG_NAME))["items"]

    assert first["name"] == "\n".join(LONG_NAME)
    assert second["name"] == "Wooden stake"


@pytest.mark.parametrize("text", ["Paid", "7", "Fax: 7"])
def test_text_below_a_short_name_is_a_leftover(text: str) -> None:
    assert text in list_leftovers(vary_row(name=("Garden gnome", text)))


@pytest.mark.parametrize("place", range(7))
@pytest.mark.parametrize("text", WRONG_NUMBERS)
def test_number_with_another_form_is_a_leftover(place: int, text: str) -> None:
    list_leftovers(change_cell(place, text))


@pytest.mark.parametrize("place", range(7))
@pytest.mark.parametrize("text", ["7", "Paid"])
def test_text_below_or_before_a_number_is_a_leftover(place: int, text: str) -> None:
    printed = GNOME.numbers[place]

    list_leftovers(change_cell(place, f"{printed}\n{text}"))
    list_leftovers(change_cell(place, f"{text} {printed}"))
    list_leftovers(change_cell(place, f"{printed} {text}"))


@pytest.mark.parametrize("rate", ["20%", "20% (G1)", "5.5% (G)", "0% (GNM)"])
def test_rate_may_have_a_code(rate: str) -> None:
    number, _, code = rate.partition("% ")
    rows = (MadeRow(numbers=change(GNOME.numbers, RATE, rate)),)
    sums = (rate, "2,740", "548", "3,288")
    fields = read_fields(vary(rows=rows, rates=(sums,)))
    first = fields["items"][0]

    assert first["vat_rate"] == number.removesuffix("%")
    assert first.get("vat_code", "") == code.strip("()")


@pytest.mark.parametrize("rate", WRONG_RATES)
def test_rate_with_another_form_is_a_leftover(rate: str) -> None:
    list_leftovers(change_cell(RATE, rate))


@pytest.mark.parametrize(("break_at", "comment"), BREAKS)
def test_table_goes_on_on_the_next_page(break_at: int, comment: tuple[str, ...]) -> None:
    rows: list[MadeRow | str] = [GNOME, STAKE]
    rows.insert(break_at, PAGE_BREAK)
    changed = vary(rows=tuple(rows), comment=comment)
    texts = [text.text for text in read_complete(changed).variable_texts]

    assert len(read_fields(changed)["items"]) == 2
    assert list_warnings(changed) == list_warnings(PLAIN)
    assert texts == ["7.1.4"]


def test_comment_on_a_page_without_items_is_a_leftover() -> None:
    changed = vary(rows=(GNOME, STAKE, PAGE_BREAK), comment=("One.",))

    assert "One." in list_leftovers(changed)


@pytest.mark.parametrize("comment", COMMENTS)
def test_comment_is_read_without_a_warning(comment: tuple[str, ...]) -> None:
    changed = vary(comment=comment)
    lines = filter(None, comment)

    assert read_fields(changed)["comment"] == "\n".join(lines)
    assert list_warnings(changed) == list_warnings(PLAIN)


@pytest.mark.parametrize("pair", [INVOICE_NUMBER, DUE_DATE, CUSTOMER_CODE, PAYMENT])
def test_words_of_a_label_in_a_comment_are_a_warning(pair: tuple[Label, Label]) -> None:
    for label in pair:
        for words in list_words(label):
            line = f"Please see the {words} above."
            changed = vary(comment=("One.", line))

            assert read_fields(changed)["comment"] == f"One.\n{line}"
            assert list_warnings(changed) == [*list_warnings(PLAIN), "labelled_line_in_text"]


@pytest.mark.parametrize(
    "line",
    [
        *("Payment due: 2031. Feb 28.", "See Invoice total 7", "invoice no. 7", "Sum: 7", "Sum", "Amount 7"),
        *("Discount      7", "Partner code", "See your partner code: 7"),
    ],
)
def test_label_or_gap_in_a_comment_is_a_leftover(line: str) -> None:
    assert list_leftovers(vary(comment=("One.", line, "Two.")))


@pytest.mark.parametrize(
    ("left", "baseline", "size"),
    [
        (21.5, 404, USUAL),
        (21.5, 416, USUAL),
        (60, 399.5, USUAL),
        (21.7, 386, TABLE),
        (120, 366.1, TABLE),
        (205, 386, TABLE),
        (225, 371, TABLE),
        (225, 392, TABLE),
        (300, 340, TABLE),
        (225, 353.2, TABLE),
        (444, 353.2, TABLE),
        (21.7, 353.2, TABLE),
        (100, 332.2, TABLE),
        (240, 364.6, TABLE),
        (560, 386, TABLE),
    ],
)
@pytest.mark.parametrize("text", ["Paid", "7"])
def test_stray_text_at_the_table_is_a_leftover(left: float, baseline: float, size: float, text: str) -> None:
    list_leftovers(vary(extra=((1, left, baseline, text, size),)))


@pytest.mark.parametrize("words", [{}, FOREIGN_WORDS])
def test_text_on_a_later_page_is_a_leftover(words: Words) -> None:
    rows = (GNOME, PAGE_BREAK, STAKE)

    for baseline in (25, 80, 300, 766, 810, 830):
        extra = (2, 21.7, baseline, "Paid", TABLE)
        changed = vary(words=words, rows=rows, extra=(extra,))
        assert "Paid" in list_leftovers(changed)


def test_document_without_items_is_read() -> None:
    zeros = ("0", "0", "0")
    changed = vary(rows=(), rates=(), sums=zeros, total="0 HUF")
    fields = read_fields(changed)

    assert fields["total"] == "0"
    assert fields["items"] == fields["vat_rates"] == []
    assert not list_warnings(changed)


@pytest.mark.parametrize("step", [5.9, 6, 6.7, 7.5, 8.2])
def test_name_can_have_any_step_of_the_browser(step: float) -> None:
    invoice = replace(vary_row(name=LONG_NAME), name_step=step)
    items = read_fields(invoice)["items"]

    assert items[0]["name"] == "\n".join(LONG_NAME)


@pytest.mark.parametrize("distance", [21.9, 23, 24.1, 24.5])
def test_comment_can_have_any_distance_of_the_browser(distance: float) -> None:
    fields = read_fields(vary(comment=("One.",), comment_distance=distance))

    assert fields["comment"] == "One."


@pytest.mark.parametrize("step", [5, 9.2])
def test_name_line_at_another_distance_is_a_leftover(step: float) -> None:
    assert list_leftovers(replace(vary_row(name=LONG_NAME), name_step=step))


@pytest.mark.parametrize("distance", [21.5, 25, 36])
def test_comment_at_another_distance_is_a_leftover(distance: float) -> None:
    assert "One." in list_leftovers(vary(comment=("One.",), comment_distance=distance))
