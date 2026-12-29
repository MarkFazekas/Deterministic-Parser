"""Tests of the schema Invoice / Terms and Notes with made-up receipts; the samples are in `cases`."""

from itertools import compress, product
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from terms_and_notes import DISCOUNT, EMPTY, OLD, OLD_EMPTY, PLAIN, SUBTOTAL, TOTAL, list_warnings, read_fields, vary

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_terms_receipts import MadeReceipt

POTTERY, CLAY = PLAIN.items
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "kind": "receipt",
        "receipt_number": "T-501",
        "payment_date": "2031-05-03",
        "currency": "USD",
        "total": "79.25",
        "amount_paid": "79.25",
        "seller_name": "Maple Test Lessons",
        "seller_details": "555 0100\n8 Invented Lane\nhttps://maple.example",
        "buyer": "Sam Placeholder\nsam@maple.example\nNowhere",
        "items": [
            {"name": "Pottery lessons with\na test wheel", "price": "45.00", "quantity": "2", "subtotal": "90.00"},
            {"name": "Clay", "price": "7.50", "quantity": "1", "subtotal": "7.50"},
        ],
        "subtotal": "97.50",
        "discount": "-18.25",
        "terms": "Bring an apron.\nLessons start at ten.",
    }
)
# The parts that can be missing, and the field that is empty then.
PARTS: Mapping[str, str] = MappingProxyType(
    {
        "seller_details": "seller_details",
        "buyer": "buyer",
        "number": "receipt_number",
        "day": "payment_date",
        "terms": "terms",
    }
)
# For each part whether it is missing.
CHOICES = tuple(product((True, False), repeat=len(PARTS)))
LONGEST_DAY = "September 30, 2032"
# It fills a line.
LONG_NUMBER = "9" * 77


def without(*names: str) -> dict[str, object]:
    """Returns the fields of the plain receipt without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def test_plain_receipt() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


def test_older_form_has_a_total_and_no_paid_amount() -> None:
    assert read_fields(OLD) == without("amount_paid")
    assert not list_warnings(OLD)


def test_paid_amount_without_a_total() -> None:
    assert read_fields(vary(rows=(SUBTOTAL, DISCOUNT))) == without("total")


def test_totals_without_a_discount() -> None:
    rows = (("Subtotal", "$97.50"), ("Total (USD)", "$97.50"))

    fields = read_fields(vary(rows=rows, last=("Amount Paid (USD)", "$97.50")))

    assert "discount" not in fields
    assert fields["total"] == "97.50"


@pytest.mark.parametrize("choice", CHOICES)
def test_every_combination_of_optional_parts(choice: tuple[bool, ...]) -> None:
    missing = tuple(compress(PARTS, choice))
    empty = [PARTS[name] for name in missing]
    changed = vary(**dict.fromkeys(missing, ()))

    assert read_fields(changed) == without(*empty)


@pytest.mark.parametrize("missing", PARTS)
def test_older_form_without_a_part(missing: str) -> None:
    changed = vary(OLD, **{missing: ()})

    assert read_fields(changed) == without("amount_paid", PARTS[missing])


def test_seller_can_be_missing() -> None:
    changed = vary(seller_name=(), seller_details=())

    assert read_fields(changed) == without("seller_name", "seller_details")


@pytest.mark.parametrize(
    ("receipt", "last"),
    [
        (EMPTY, "amount_paid"),
        (OLD_EMPTY, "total"),
    ],
)
def test_receipt_without_items(receipt: MadeReceipt, last: str) -> None:
    fields = read_fields(receipt)

    assert not fields["items"]
    assert fields[last] == "0.00"


@pytest.mark.parametrize("scale", [0.5, 0.8, 1.1])
def test_other_scale(scale: float) -> None:
    assert read_fields(vary(scale=scale)) == FIELDS


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(seller_name=("Maple Test Lessons", "and Friends")), "seller_name", "Maple Test Lessons\nand Friends"),
        (vary(buyer=("Billed to", *"ABCDEFG")), "buyer", "\n".join("ABCDEFG")),
        (vary(buyer=("Billed to", "Total Tools Ltd")), "buyer", "Total Tools Ltd"),
        (vary(number=("Receipt No", LONG_NUMBER, "88")), "receipt_number", f"{LONG_NUMBER}\n88"),
        (vary(day=("Date Paid", LONGEST_DAY)), "payment_date", "2032-09-30"),
        (vary(terms=("Terms & Notes", "Discount codes: none")), "terms", "Discount codes: none"),
    ],
)
def test_data_is_returned_as_printed(changed: MadeReceipt, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


@pytest.mark.parametrize("plain", [PLAIN, OLD], ids=["new", "old"])
def test_names_of_several_lengths(plain: MadeReceipt) -> None:
    names = ["a", "a\nb", "a\nb\nc", "a\nb\nc\nd"]
    lines = [tuple(name.split("\n")) for name in names]
    items = tuple((name, "$2.00", "3.5", "$7.00") for name in lines)
    last = (plain.last[0], "$28.00")

    rows = (("Subtotal", "$28.00"),)
    fields = read_fields(vary(plain, items=items, rows=rows, last=last))

    assert [item["name"] for item in fields["items"]] == names


@pytest.mark.parametrize(
    ("symbol", "code"),
    [("CA$", "CAD"), ("$", "AUD"), ("\N{POUND SIGN}", "GBP"), ("CHF ", "CHF")],
)
def test_currency(symbol: str, code: str) -> None:
    amount = f"{symbol}1,250.00"
    changed = vary(
        items=((("Clay",), f"{symbol}12.5000", "100", amount),),
        rows=(("Subtotal", amount), (f"Total ({code})", amount)),
        last=(f"Amount Paid ({code})", amount),
    )

    assert read_fields(changed)["currency"] == code
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "changed",
    [
        vary(items=(POTTERY, (("Clay",), "$7.50", "2", "$7.50"))),
        vary(rows=(("Subtotal", "$97.60"), DISCOUNT, TOTAL)),
        vary(rows=(SUBTOTAL, ("Discount", "-$18.20"), TOTAL)),
        vary(rows=(SUBTOTAL, DISCOUNT), last=("Amount Paid (USD)", "$79.00")),
        vary(last=("Amount Paid (USD)", "$40.00")),
        vary(OLD, last=("Total (USD)", "$79.00")),
    ],
)
def test_amounts_that_do_not_add_up(changed: MadeReceipt) -> None:
    assert "amounts_do_not_add_up" in list_warnings(changed)


@pytest.mark.parametrize("name", ["headers", "terms"])
def test_heading_of_a_free_text_may_be_unknown(name: str) -> None:
    printed = getattr(PLAIN, name)
    lines = ("Something else", *printed[1:])
    changed = vary(**{name: lines})

    assert read_fields(changed) == FIELDS
    assert list_warnings(changed) == ["unknown_label"]
