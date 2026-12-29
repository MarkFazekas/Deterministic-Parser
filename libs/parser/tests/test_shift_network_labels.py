"""Tests of labels inside the texts of Invoice / Shift Network, and of texts at the top of a page."""

from typing import TYPE_CHECKING

import pytest
from made_orders import PAGE_BREAK
from shift_network import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary

if TYPE_CHECKING:
    from made_orders import MadeOrder

_, DISCOUNT = PLAIN.items
CLEAR_LABELS = ("TO: Alex", "Due Date 05/06/2031", "DUE DATE 05/06/2031", "Invoice # 55", "Balance Due Now $5.00")
UNKNOWN_LABELS = ("VAT ID: 5", "Late Fee: $5.00", "Order #: 5", "Courier: Bob")
FULL_LINE = "Pottery lesson with a kiln, a wheel, some clay and tools for new hands"


def with_text(name: str, text: str) -> MadeOrder:
    """Puts a text into a line of a party, or into the description of a row."""
    changes: dict[str, object] = {
        "payments": (("5/6/2031", (text,), "$50.00"),),
        "dues": (("6/7/2031", (text,), "$25.00"),),
    }
    return vary(**{name: changes.get(name, ("Maple", text))})


@pytest.mark.parametrize(
    "number",
    ["70311 PO: 88", "PO: 88", "Order #: 5", "70311 Date May 1", *(f"70311 {label}" for label in CLEAR_LABELS)],
)
def test_label_in_the_invoice_number(number: str) -> None:
    joined = " | ".join(list_leftovers(vary(number=(number,))))

    assert number in joined


@pytest.mark.parametrize("number", ["70311 Paid", "70311 88", "Paid", "05/06/2031", "2031-05-06", "-"])
def test_text_that_is_no_invoice_number(number: str) -> None:
    assert number in " | ".join(list_leftovers(vary(number=(number,))))


@pytest.mark.parametrize("number", ["70311", "INV-2031/7", "A7"])
def test_forms_of_an_invoice_number(number: str) -> None:
    assert read_fields(vary(number=(number,)))["invoice_number"] == number


@pytest.mark.parametrize("name", ["payments", "dues"])
@pytest.mark.parametrize("text", ["Card, Fax: 5", "Card (Visa) Fax: 5", "Card (Fax: 5"])
def test_unknown_label_inside_a_description(name: str, text: str) -> None:
    assert text in list_leftovers(with_text(name, text))


def test_colon_in_the_brackets_of_a_payment() -> None:
    assert not list_warnings(with_text("payments", "Card (Visa: 0000)"))


@pytest.mark.parametrize("name", ["seller", "buyer", "payments", "dues"])
@pytest.mark.parametrize("label", CLEAR_LABELS)
def test_clear_label_inside_a_line(name: str, label: str) -> None:
    text = f"Card {label}"

    assert text in list_leftovers(with_text(name, text))


@pytest.mark.parametrize("name", ["seller", "buyer"])
def test_clear_label_behind_a_full_stop(name: str) -> None:
    assert "Hut.due date 17" in list_leftovers(with_text(name, "Hut.due date 17"))


@pytest.mark.parametrize("name", ["seller", "buyer"])
@pytest.mark.parametrize("line", UNKNOWN_LABELS)
def test_unknown_label_in_a_party_is_a_warning(name: str, line: str) -> None:
    changed = with_text(name, line)

    assert read_fields(changed)[name] == f"Maple\n{line}"
    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("line", ["Maple Ltd. (Tax number: 5)", "https://maple.example.com"])
def test_colon_that_is_normal_in_a_party(line: str) -> None:
    assert not list_warnings(with_text("buyer", line))


@pytest.mark.parametrize("name", ["payments", "dues"])
@pytest.mark.parametrize("text", UNKNOWN_LABELS)
def test_unknown_label_as_a_description(name: str, text: str) -> None:
    assert text in list_leftovers(with_text(name, text))


def test_labels_inside_an_item_are_a_part_of_it() -> None:
    lines = ("Clay What you get: Due Date and more", "Also: a wheel")
    changed = vary(items=(("2", lines, "$40.00", "$80.00"), DISCOUNT))

    row = read_complete(changed).data.model_dump()["items"][0]

    assert row["description"] == "\n".join(lines)
    assert not list_warnings(changed)


@pytest.mark.parametrize("text", ["7", "VAT ID: 5", "a"])
@pytest.mark.parametrize("lines", [("Clay",), (FULL_LINE, "Clay")])
def test_stray_text_at_the_top_of_a_page(lines: tuple[str, ...], text: str) -> None:
    description = (*lines, f"{PAGE_BREAK}{text}")
    changed = vary(items=(("2", description, "$40.00", "$80.00"), DISCOUNT))

    assert text in list_leftovers(changed)


@pytest.mark.parametrize("phone", ["05/06/2031", "2031-05-06", "-", "7", "( )"])
def test_text_that_is_no_phone_number(phone: str) -> None:
    line = f"Customer Support Phone: {phone}"

    assert line in list_leftovers(vary(closing=((43.66, line),)))
