"""Tests of the words about the state of the document, such as "void", in the free texts of all designs of billingo."""

from typing import TYPE_CHECKING, Any

import pytest
from billingo_all import EACH_DESIGN

if TYPE_CHECKING:
    from collections.abc import Iterator

    from billingo_all import Design

pytestmark = EACH_DESIGN
MESSAGE = "unknown_message"
QUANTITY = 0


def with_method(design: Design, method: str) -> Any:  # noqa: ANN401 -- each design has documents of its own
    """Changes the payment method, which stands beside or below the due date."""
    name = "right" if hasattr(design.plain, "right") else "details"
    *dates, (label, _) = getattr(design.plain, name)
    return design.vary(**{name: (*dates, (label, method))})


def vary_state(design: Design, state: str) -> Iterator[Any]:
    """Puts a word into each free text."""
    yield from vary_parties(design, state)
    yield with_method(design, state)
    yield design.vary_row(note=(state,))
    for name in ("comment", "legal", "service"):
        yield design.vary(**{name: ("Fly it.", state)})


def vary_parties(design: Design, state: str) -> Iterator[Any]:
    plain = design.plain
    yield design.vary(seller_name=(state,))
    yield design.vary(buyer_name=(*plain.buyer_name, state))
    yield design.vary(seller_address=(*plain.seller_address, state))
    yield design.vary(buyer_address=(state, *plain.buyer_address))
    yield design.vary(seller=(("{bank}", state),))


@pytest.mark.parametrize("state", ["CANCELLED", "Void", "Paid"])
def test_state_is_never_silent(design: Design, state: str) -> None:
    for changed in vary_state(design, state):
        assert design.list_warnings(changed) == [MESSAGE]


@pytest.mark.parametrize("sentence", ["Invoice cancelled", "This invoice is void"])
def test_sentence_about_the_state_warns(design: Design, sentence: str) -> None:
    for changed in vary_state(design, sentence):
        assert design.list_warnings(changed) == [MESSAGE]


def test_unit_can_be_a_state(design: Design) -> None:
    count, _ = design.row.numbers[QUANTITY].split()
    changed = design.vary_row(numbers=design.change_number(QUANTITY, f"{count} void"))

    assert design.list_warnings(changed) == [MESSAGE]


@pytest.mark.parametrize(
    ("name", "codes"),
    [
        ("Paper kite void", [MESSAGE]),
        ("CANCELLED", [MESSAGE]),
        ("Deposit", []),
        ("Sample", []),
        ("Paid parking", []),
    ],
)
def test_name_of_an_item(design: Design, name: str, codes: list[str]) -> None:
    assert design.list_warnings(design.vary_row(name=name)) == codes


def test_usual_text_is_no_state(design: Design) -> None:
    for changed in (
        design.vary(seller_name=("Copy Shop Ltd",)),
        with_method(design, "Credit card"),
        design.vary(legal=("Keep the receipt in a dry place for two years.",)),
    ):
        assert not design.list_warnings(changed)
