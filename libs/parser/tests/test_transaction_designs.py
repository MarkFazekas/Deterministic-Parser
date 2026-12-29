"""Tests of what must hold for both designs of Invoice / Transaction Details: no wrong payment, and no lost items."""

from io import BytesIO
from typing import TYPE_CHECKING

import boxed_transactions
import pytest
import transaction_details
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_transactions import STATUS
from pypdf import PdfReader, PdfWriter
from test_cases import CASES

if TYPE_CHECKING:
    from types import ModuleType

SAMPLES = CASES / "shipped" / "invoice" / "transaction-details"
TYPE = "Transaction type"
LOST_ITEMS = "The items add up to "
NO_ORDER = "The page has no items, so they add up to 0.00, but the total of the purchase is -49.05."

DESIGNS = (transaction_details, boxed_transactions)

pytestmark = pytest.mark.parametrize("design", DESIGNS, ids=("later", "older"))


def remove_page(version: str, number: int) -> bytes:
    """Takes a page out of the sample with several pages."""
    sample = SAMPLES / version / "several-pages"
    writer = PdfWriter(PdfReader(sample / "document.pdf"))
    writer.remove_page(number)
    changed = BytesIO()
    writer.write(changed)
    return changed.getvalue()


# Items


def test_items_without_their_total(design: ModuleType) -> None:
    assert design.is_left("Order details", design.vary(order_total=("", "")))


def test_page_without_the_items(design: ModuleType) -> None:
    assert design.list_warnings(design.vary(items=())) == [NO_ORDER]


def test_page_without_items_and_purchase(design: ModuleType) -> None:
    nothing = "$0,00 USD"
    names = dict(design.PLAIN.rows)
    rows = tuple(dict.fromkeys(names, nothing).items())
    made = design.vary(items=(), rows=rows, gross=nothing)

    assert not design.list_warnings(made)


def test_sample_without_its_middle_page(design: ModuleType) -> None:
    """In the later design, the lost page has the total of the order, and in the older one only items."""
    if design is boxed_transactions:
        answer = parse_as(Complete, remove_page("0002", 1), SHIPPED_LIBRARY)
        assert any(warning.message.startswith(LOST_ITEMS) for warning in answer.warnings)
    else:
        left = parse_as(Incomplete, remove_page("0001", 1), SHIPPED_LIBRARY).leftovers
        assert "Order details" in [leftover.text for leftover in left]


# Status and type


@pytest.mark.parametrize(
    "words",
    [
        ("Completed Reimbursed",),
        ("Completed Money back",),
        ("Completed Rejected",),
        ("Completed Not completed",),
        ("CompletedAfterCheck",),
        ("Completed and afterwards", "voided"),
    ],
)
def test_other_status(design: ModuleType, words: tuple[str, ...]) -> None:
    assert design.is_left(words[0], design.vary_field(STATUS, *words))


@pytest.mark.parametrize(
    "kind", ["Reimbursed", "Reimbursement", "Money back", "Blocked", "Rejected", "Not completed", "Not yet processed"]
)
def test_type_of_a_payment_that_did_not_go_through(design: ModuleType, kind: str) -> None:
    assert design.is_left(kind, design.vary_field(TYPE, kind))


def test_return_on_the_next_line_of_the_type(design: ModuleType) -> None:
    first = "Payment and afterwards"
    harmless = design.read_fields(design.vary_field(TYPE, first, "postedAfterwards"))

    assert harmless["transaction_type"] == f"{first}\npostedAfterwards"
    assert design.is_left(first, design.vary_field(TYPE, first, "voidedAfterwards"))


def test_word_of_a_return_that_is_broken(design: ModuleType) -> None:
    # The letters of the later design are smaller.
    first = "PaymentAndAfterwardsMayRe" if design is transaction_details else "PaymentAndAfterwardsRe"
    harmless = design.read_fields(design.vary_field(TYPE, first, "ported"))

    assert harmless["transaction_type"] == f"{first}\nported"
    assert design.is_left(first, design.vary_field(TYPE, first, "funded"))


@pytest.mark.parametrize("word", ["Refunded", "Canceled", "Pending", "Rejected", "Not completed"])
def test_hint_about_tracking_that_tells_of_a_return(design: ModuleType, word: str) -> None:
    hint = f"The payment is {word}."

    assert design.is_left(hint, design.vary(tracking=(hint,)))


# Address, receiver and fee


@pytest.mark.parametrize("line", ["Refunded", "Pending", "Not verified", "Partially refunded", "On hold", "COMPLETED"])
@pytest.mark.parametrize("place", [0, 2, 3])
def test_state_as_a_line_of_the_address(design: ModuleType, line: str, place: int) -> None:
    address = list(design.PLAIN.address)
    address.insert(place, line)

    assert design.is_left(line, design.vary(address=tuple(address)))


@pytest.mark.parametrize("line", ["Holdings", "Pending Lane 5", "Return Path Ltd"])
def test_address_with_a_word_like_a_state(design: ModuleType, line: str) -> None:
    made = design.vary(address=("Sam Placeholder", line, "Nowhere"))
    fields = design.read_fields(made)

    assert fields["billing_address"] == f"Sam Placeholder\n{line}\nNowhere"


@pytest.mark.parametrize("status", ["Refunded - Verified", "Not - Verified", "Never - Verified"])
def test_other_words_before_the_status_of_the_receiver(design: ModuleType, status: str) -> None:
    text = f"The receiver of this payment is {status}"

    assert design.is_left(text, design.vary(receiver_status=text))


def test_country_before_the_status_of_the_receiver(design: ModuleType) -> None:
    text = "The receiver of this payment is Non-US - Verified"

    assert design.read_fields(design.vary(receiver_status=text))["receiver_status"] == "Non-US - Verified"


@pytest.mark.parametrize(
    "name", ["Pay 7", "$ Pay", "£ Pay", "Discount", "Net Amount", "Sales Tax", "Refunded", "Reimbursed", "Rejected"]
)
def test_other_name_of_the_fee(design: ModuleType, name: str) -> None:
    label = f"{name} Transaction Fee"

    assert design.is_left("Transaction Fee", design.vary_row("Sample Pay Transaction Fee", "$0,00 USD", label))
