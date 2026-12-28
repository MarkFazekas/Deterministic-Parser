"""Tests of made-up invoices like Invoice / Wise Web with another text beside a value, or alone in its column."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from wise_web import PLAIN, list_leftovers, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_invoices import MadeInvoice

STAMP = "No"
TERMS_LABEL, TERMS_TEXT = PLAIN.terms
BANK_LABEL, BANK_NAME, ACCOUNT = PLAIN.bank
# In another language, any wording is accepted as a label.
FOREIGN_ROWS = (
    ("NET AMOUNT", "$ 92.50"),
    ("REBATE", "$ -10"),
    ("VAT RATE", "10 %"),
    ("VAT", "$ 8.25"),
    ("DELIVERY", "$ 5"),
)
FOREIGN_BANK = ("PAY INTO", BANK_NAME, ACCOUNT)
FOREIGN = replace(PLAIN, rows=FOREIGN_ROWS, total=("TO PAY", "US$ 95.75"), bank=FOREIGN_BANK)


def add_stamp(invoice: MadeInvoice, left: float, baseline: float) -> MadeInvoice:
    stamp = (left, baseline, STAMP, 10)
    return replace(invoice, extra=(stamp,))


@pytest.mark.parametrize(
    ("left", "baseline", "line"),
    [
        (120, 109, ["A-17", STAMP]),
        (265, 109, ["27/12/2026", STAMP]),
        (390, 109, ["11/01/2027", STAMP]),
        (152, 163, [PLAIN.buyer[0], STAMP]),
        (150, 174.5, [PLAIN.buyer[1], STAMP]),
        (276, 163, [*PLAIN.seller, STAMP]),
        (360, 163, [*PLAIN.purchase_order, STAMP]),
        (130, 254, ["Garden chair", STAMP]),
        (330, 254, [STAMP, "40"]),
        (250, 343, [TERMS_TEXT, STAMP]),
        (150, 528, [BANK_NAME, STAMP]),
        (460, 326, [TERMS_LABEL, "SUBTOTAL", STAMP, "$ 92.50"]),
        (300, 45, [STAMP]),
    ],
    ids=[
        "invoice number",
        "issue date",
        "due date",
        "buyer",
        "second line of the buyer",
        "seller",
        "purchase order",
        "description",
        "unit cost",
        "terms",
        "bank details",
        "subtotal",
        "title",
    ],
)
def test_text_beside_a_value_is_a_leftover(left: float, baseline: float, line: list[str]) -> None:
    assert list_leftovers(add_stamp(PLAIN, left, baseline)) == line


@pytest.mark.parametrize(
    ("invoice", "left", "baseline", "block"),
    [
        (PLAIN, 120, 326, [TERMS_LABEL, STAMP, TERMS_TEXT]),
        (FOREIGN, 120, 326, [TERMS_LABEL, STAMP, TERMS_TEXT]),
        (PLAIN, 250, 511, [BANK_LABEL, STAMP, BANK_NAME, ACCOUNT]),
        (FOREIGN, 250, 511, [FOREIGN_BANK[0], STAMP, BANK_NAME, ACCOUNT]),
    ],
    ids=["terms", "terms in another language", "bank details", "bank details in another language"],
)
def test_text_beside_a_label_is_a_leftover(
    invoice: MadeInvoice, left: float, baseline: float, block: list[str]
) -> None:
    assert list_leftovers(add_stamp(invoice, left, baseline)) == block


@pytest.mark.parametrize(
    ("changed", "left", "baseline"),
    [
        (replace(PLAIN, top_texts=("", "27/12/2026", "11/01/2027")), 120, 109),
        (PLAIN, 120, 120.5),
        (PLAIN, 90, 186),
        (PLAIN, 220, 174.5),
        (replace(PLAIN, purchase_order=()), 340, 163),
        (replace(PLAIN, items=(("", "92.5", "1", "92.5"),)), 120, 254),
        (PLAIN, 120, 278),
        (PLAIN, 120, 354.5),
        (PLAIN, 120, 551),
    ],
    ids=[
        "no invoice number",
        "below the invoice number",
        "buyer",
        "seller",
        "no purchase order",
        "no description",
        "description",
        "terms",
        "bank details",
    ],
)
def test_text_away_from_the_edge_is_a_leftover(changed: MadeInvoice, left: float, baseline: float) -> None:
    assert list_leftovers(add_stamp(changed, left, baseline)) == [STAMP]


def test_word_that_touches_an_amount_is_a_leftover() -> None:
    changed = add_stamp(PLAIN, 497, 326)

    assert "No$ 92.50" in list_leftovers(changed)


@pytest.mark.parametrize("left", [179, 303], ids=["issue date", "due date"])
def test_line_below_a_date_is_a_leftover(left: float) -> None:
    assert list_leftovers(add_stamp(PLAIN, left, 120.5)) == [STAMP]


WRAPPED = "in red and blue"


# Where a number with one digit starts in each column.
NUMBER_COLUMNS = MappingProxyType({"unit cost": 365.4, "quantity": 451.4, "amount": 536.4})
NUMBER_LINES = MappingProxyType({"above": 240, "wrapped line": 264.5, "right below": 289, "below": 296})


@pytest.mark.parametrize("left", NUMBER_COLUMNS.values(), ids=NUMBER_COLUMNS)
@pytest.mark.parametrize("baseline", NUMBER_LINES.values(), ids=NUMBER_LINES)
def test_lone_number_is_no_item(left: float, baseline: float) -> None:
    chair, cushion = PLAIN.items
    items = (chair, (WRAPPED,), cushion)
    number = (left, baseline, "7", 10)
    changed = replace(PLAIN, items=items, extra=(number,))

    partial = read_incomplete(changed)

    assert [leftover.text for leftover in partial.leftovers] == ["7"]
    fields = partial.model_dump(mode="json")["data"]
    descriptions = [item["description"] for item in fields["items"]]
    assert descriptions == [f"Garden chair\n{WRAPPED}", "Cushion"]


NARROW_GAPS = ("Late   payment  costs 2 percent:", "- in the first month", "   - and in any later one")


def test_narrow_gaps_belong_to_a_text() -> None:
    changed = replace(
        PLAIN,
        buyer=NARROW_GAPS[1:],
        terms=(TERMS_LABEL, *NARROW_GAPS),
        bank=(BANK_LABEL, *NARROW_GAPS),
    )
    lines = ["Late payment costs 2 percent:", "- in the first month", "- and in any later one"]

    fields = read_fields(changed)

    assert fields["buyer"] == "\n".join(lines[1:])
    assert fields["terms"] == fields["bank_details"] == "\n".join(lines)


@pytest.mark.parametrize(
    ("line", "leftovers"),
    [("IBAN     XX00 0000", ["IBAN", "XX00 0000"]), ("     Second branch", ["Second branch"])],
    ids=["in the line", "at its start"],
)
def test_wide_gap_is_like_that_to_another_text(line: str, leftovers: list[str]) -> None:
    changed = replace(PLAIN, bank=(BANK_LABEL, BANK_NAME, line, ACCOUNT))

    assert list_leftovers(changed) == leftovers
