"""Tests of doubtful headings and texts in the pages of Invoice / Transaction Details, which stay leftovers."""

from dataclasses import replace

import pytest
from made_transactions import PAGE_BREAK
from transaction_details import FIELDS, PLAIN, SHORT, is_left, read_fields, vary

CARD = "Card and the Processor Response Details"


@pytest.mark.parametrize("name", ["address_heading", "order_heading", "rows_heading", "page_title", "contact_label"])
def test_other_heading(name: str) -> None:
    assert is_left("Refund details", vary(**{name: "Refund details"}))


@pytest.mark.parametrize("line", ["Transaction ID 17", "See transaction id 5", "Reason", "Date: 5", "Memo"])
def test_known_label_in_a_text(line: str) -> None:
    assert is_left(line, vary(address=("Sam Placeholder", line, "Nowhere")))
    assert is_left(line, replace(SHORT, memo=("Two tiles", line)))


@pytest.mark.parametrize("state", ["Not confirmed", "Not Confirmed 7", "Confirmed\nPaid", "ConfirmedPaid", "CONFIRMED"])
def test_other_state_of_the_address(state: str) -> None:
    lines = state.split("\n")
    changed = vary(address=("Sam Placeholder", *lines))

    assert is_left(lines[0], changed)


def test_state_without_an_address() -> None:
    assert is_left("Confirmed", vary(address=("Confirmed",)))


def test_known_label_in_a_name() -> None:
    assert is_left("Transaction ID 5", vary(receiver=("Transaction ID 5",)))


@pytest.mark.parametrize("line", ["Number 17 was sent.", "Carrier: Test.", "Sent"])
def test_data_about_a_parcel(line: str) -> None:
    assert is_left(line, vary(tracking=(line,)))


# The earlier design prints it in another font, whose top is nearer to the heading: 21.94 or 22.44 points below it. The
# font of these pages adds 0.375 to the distance.
@pytest.mark.parametrize("distance", [21.565, 22.065])
def test_hint_about_tracking_in_another_font(distance: float) -> None:
    hint = "The payment is Refunded."
    near = vary(to_hint=distance)

    assert read_fields(near) == FIELDS
    assert is_left(hint, replace(near, tracking=(hint,)))


def test_hint_about_tracking_too_near_to_its_heading() -> None:
    assert is_left("Tracking Information", vary(to_hint=21.4))


@pytest.mark.parametrize("status", ["of this payment is Verified 7", "of this payment is Paid", "is Verified"])
def test_other_status_of_the_receiver(status: str) -> None:
    text = f"The receiver {status}"

    assert is_left(text, vary(receiver_status=text))


@pytest.mark.parametrize("text", ["Notice: something else", "Need help? Transaction ID 17", "Need help?"])
def test_other_text_in_the_box(text: str) -> None:
    assert is_left(text, vary(help_text=text))


@pytest.mark.parametrize("text", ["Refunded", "Paid", "Fee: 5", "Paid 7", "Invoice ID"])
def test_other_text_instead_of_the_link(text: str) -> None:
    assert is_left(text, vary(link=text))


@pytest.mark.parametrize("card", [("Bank details", "Account 17"), (CARD, "Invoice ID 17")])
def test_other_text_about_the_card(card: tuple[str, ...]) -> None:
    assert is_left(card[0], vary(card=card))


@pytest.mark.parametrize(
    ("name", "lines"),
    [
        ("address", ("Sam Placeholder",)),
        ("memo", ("Two tiles",)),
        ("receiver", ("Maple Test Goods",)),
        ("card", (CARD, "Card check: passed")),
    ],
)
def test_stray_text_at_the_top_of_a_page(name: str, lines: tuple[str, ...]) -> None:
    text = (*lines, f"{PAGE_BREAK}Stray")

    assert is_left("Stray", vary(items=(), **{name: text}))


def test_stray_text_at_the_top_instead_of_the_link() -> None:
    assert is_left("Stray", replace(SHORT, link=f"{PAGE_BREAK}Stray"))


def test_text_in_the_margin_of_the_next_page() -> None:
    help_text = PAGE_BREAK + PLAIN.help_text
    stray = (48.5, 12, "Paid", 7)

    assert is_left("Paid", vary(help_text=help_text, late_extra=(stray,)))
