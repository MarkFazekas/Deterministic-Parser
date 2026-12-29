"""Tests of the amounts, the card numbers and texts that stand side by side in Transaction statement / Card Payment."""

from typing import TYPE_CHECKING

import pytest
from card_payment import PLAIN, list_leftovers, list_warnings, read_fields, read_incomplete, vary

if TYPE_CHECKING:
    from made_statements import ExtraText, MadeStatement

UNCLEAR_AMOUNTS = (
    "42,10 EUR",
    "1.234,50 EUR",
    "$ 42.10",
    "42.10",
    "42.10 XYZ",
    "EUR",
    "EUR 42.10",
    "42 EUR",
    "42.1 EUR",
    "1.234 EUR",
    "42.10555 EUR",
    "1,234 JPY",
    "1,234 KWD",
    "42.10 KWD",
)


def with_card(printed: str) -> MadeStatement:
    return vary(details=(f"Card: {printed}",))


@pytest.mark.parametrize("printed", UNCLEAR_AMOUNTS)
def test_unclear_amount_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(amount=printed)) == [printed]


@pytest.mark.parametrize(
    "printed",
    [
        "400000******0010",
        "400000*****0010",
        "4000 00** **** 0010",
        "4000000000000010",
        "4000-0000-0000-0010",
        "400000000010",
    ],
)
def test_card_number_as_printed(printed: str) -> None:
    assert read_fields(with_card(printed))["card_number"] == printed


@pytest.mark.parametrize(
    "printed",
    ["400000******0010 12 31", "555 0199 555", "****0010", "XXXX-XXXX-XXXX-0010", "4000 0000 0000 0010 12 31"],
)
def test_other_text_at_the_card_is_a_leftover(printed: str) -> None:
    assert list_leftovers(with_card(printed)) == [printed]


@pytest.mark.parametrize(
    ("extra", "name"),
    [
        ((300, 274.8, "5.00 USD", 8.25), "description"),
        ((330, 282.2, "Fee 5.00", 4.5), "paid_to"),
        ((330, 287.4, "Fee 5.00", 4.5), "card_number"),
        ((330, 292.7, "Refunded", 4.5), "authorization_code"),
        ((110, 274.8, "x", 8.25), "value_date"),
        ((470, 274.8, "ca.", 8.25), "money_out"),
        ((500, 158.6, "closed", 8.25), "bic"),
        ((200, 153, "Closed", 12.38), "account_holder"),
        ((200, 176, "Joint account", 8.25), "account_holder_address"),
        ((200, 98.2, "Branch", 12.38), "bank_name"),
    ],
)
def test_two_texts_on_one_line_are_never_joined(extra: ExtraText, name: str) -> None:
    answer = read_incomplete(vary(extra=(extra,)))

    assert name not in answer.data
    texts = [leftover.text for leftover in answer.leftovers]
    assert extra[2] in " ".join(texts)


@pytest.mark.parametrize(
    ("missing", "extra"),
    [
        ("bank", (200, 98.2, "COPY", 12.38)),
        ("holder", (200, 153, "COPY", 12.38)),
        ("address", (200, 176, "Joint account", 8.25)),
        ("description", (260, 274.8, "Pending", 8.25)),
        ("details", (260, 282.2, "To: Shop", 4.5)),
        ("day", (80, 274.8, "Mar 6, 2031", 8.25)),
        ("amount", (480, 274.8, "5.00 EUR", 8.25)),
    ],
)
def test_text_away_from_the_edge_is_a_leftover(missing: str, extra: ExtraText) -> None:
    empty = "" if missing in {"day", "amount"} else ()
    leftovers = list_leftovers(vary(**{missing: empty}, extra=(extra,)))

    assert extra[2] in leftovers


def test_indented_line_is_no_part_of_the_address() -> None:
    extra = (200, 200.8, "Joint account", 8.25)

    assert list_leftovers(vary(extra=(extra,))) == ["Joint account"]


@pytest.mark.parametrize("second", ["Card: 1", "CARD: 1", "Terminal: 1"])
def test_second_label_on_a_line_is_a_leftover(second: str) -> None:
    _, *others = PLAIN.details
    line = f"To: CORNER SHOP {second}"

    assert line in list_leftovers(vary(details=(line, *others)))


@pytest.mark.parametrize("name", ["bank", "holder", "address"])
def test_unknown_label_in_a_name_is_a_warning(name: str) -> None:
    changed = vary(**{name: ("Phone: 55",)})

    assert "Phone: 55" in read_fields(changed).values()
    assert list_warnings(changed) == ["labelled_line_in_text"]
