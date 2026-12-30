"""Tests of the details of the payment, the comment and the texts of the items of szamlazz-hu."""

from typing import TYPE_CHECKING

import pytest
from checks import list_words
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import CLEAR_LABELS
from szamlazz_hu import PLAIN, list_leftovers, list_warnings, read_fields, vary, vary_row

if TYPE_CHECKING:
    from deterministic_parser.schema import Label
    from made_szamlazz_hu import Lines


METHOD, ORDER, SUPPLY, ISSUE = PLAIN.details


@pytest.mark.parametrize("printed", ["2031.02.03.", "3 718", "31.02.2031", "{order} x", "card {due}", "Card: 7", "7"])
def test_payment_method_is_words(printed: str) -> None:
    method = ("{method}", (printed,))
    leftovers = list_leftovers(vary(details=(method, ORDER, SUPPLY, ISSUE)))

    assert "Payment method:" in " ".join(leftovers)


def test_long_payment_method_goes_on() -> None:
    lines = ("payment with a bank card", "reader at the door")

    method = ("{method}", lines)
    fields = read_fields(vary(details=(method, ORDER, SUPPLY, ISSUE)))

    assert fields["payment_method"] == "\n".join(lines)
    assert fields["due_date"] == "2031-02-18"


@pytest.mark.parametrize(
    "details",
    [
        (("{method}", ("cash", "7")), ORDER, SUPPLY, ISSUE),
        (METHOD, ("{order}", ("LA-7031", "7")), SUPPLY, ISSUE),
        (METHOD, ORDER, ("{supply}", ("2031.02.03.", "7")), ISSUE),
        # The labels have changed their places.
        (METHOD, ORDER, ("{issue}", SUPPLY[1]), ("{supply}", ISSUE[1])),
        (METHOD, ORDER, SUPPLY, ("{supply}", ISSUE[1])),
        (METHOD, ORDER, ("Late fee:", ("31",)), SUPPLY, ISSUE),
    ],
)
def test_other_text_in_the_details_is_a_leftover(details: tuple[tuple[str, Lines], ...]) -> None:
    assert list_leftovers(vary(details=details))


@pytest.mark.parametrize("printed", ["2031.02.03.", "3 718", "Paid", "LA-7031 Paid", "LA-7031 88"])
def test_order_number_with_another_text_is_a_leftover(printed: str) -> None:
    changed = vary(details=(METHOD, ("{order}", (printed,)), SUPPLY, ISSUE))

    assert list_leftovers(changed) == ["Order number:", printed]


@pytest.mark.parametrize(
    "printed",
    ["LA-7031", "Paid", "2031.02.31.", "2031-02-03", "2031.02.03. 7", "2031.02.03. Paid"],
)
def test_date_with_another_text_is_a_leftover(printed: str) -> None:
    supply = ("{supply}", (printed,))

    assert list_leftovers(vary(details=(METHOD, ORDER, supply, ISSUE)))
    assert list_leftovers(vary(due=("{due}", printed))) == ["Payment due:", printed]


@pytest.mark.parametrize("line", ["Payment due: 7", "a Payment due: 7", "Order number: 7", "Total: 7"])
def test_label_in_a_comment_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(comment=("Hang it up.", line)))


@pytest.mark.parametrize("label", CLEAR_LABELS)
def test_words_of_a_label_in_a_comment_are_a_warning(label: Label) -> None:
    for words in list_words(label):
        line = f"Please see the {words} above."
        changed = vary(comment=("Hang it up.", line))

        assert read_fields(changed)["comment"] == f"Hang it up.\n{line}"
        assert list_warnings(changed) == ["labelled_line_in_text"]


def test_unknown_label_in_a_comment_is_a_warning() -> None:
    assert list_warnings(vary(comment=("Late fee: 7",))) == ["labelled_line_in_text"]


def test_words_with_a_colon_are_usual_in_items() -> None:
    changed = vary_row(name=("Lantern: red",), note=("Size: 7",))
    items = read_fields(changed)["items"]

    assert items[0]["note"] == "Size: 7"
    assert not list_warnings(changed)
