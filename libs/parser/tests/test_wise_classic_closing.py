"""Tests of the terms and the bank details of Invoice / Wise Classic, with made-up invoices."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from wise_classic import PLAIN, list_leftovers, read_fields

if TYPE_CHECKING:
    from made_classic_invoices import ExtraText, Lines

BANK_TEXT = "Account holder: Sample Holder\nAccount number: 000"
TERMS_TEXT = "Payment is due within 15 days."
BANK_LABEL = "BANK ACCOUNT DETAILS"
LONG_TERMS = tuple(f"{number}. Sample terms." for number in range(1, 19))


@pytest.mark.parametrize(
    ("terms", "expected"),
    [
        ((), None),
        (("Pay soon.", BANK_LABEL, "Thanks"), f"Pay soon.\n{BANK_LABEL}\nThanks"),
        ((*LONG_TERMS, None, "End"), "\n".join((*LONG_TERMS, "End"))),
        ((*LONG_TERMS, None), "\n".join(LONG_TERMS)),
        (("Pay soon.", "", "", "Thanks"), "Pay soon.\nThanks"),
    ],
    ids=["none", "label", "two pages", "bank details on the next page", "empty lines"],
)
def test_terms(terms: Lines, expected: str | None) -> None:
    label = ("TERMS",) if terms else ()
    fields = read_fields(replace(PLAIN, terms=label + terms))

    assert fields["terms"] == expected
    assert fields["bank_details"] == BANK_TEXT


@pytest.mark.parametrize(
    "details",
    [
        (),
        ("ABA rtn: 1",),
        ("Wire rtn: 1", "Bank"),
        ("Account number: 1", "Wire rtn: 1"),
        ("Bank", "TERMS", "Free"),
    ],
)
def test_bank_details(details: tuple[str, ...]) -> None:
    label = (BANK_LABEL,) if details else ()
    fields = read_fields(replace(PLAIN, bank=label + details))

    assert fields["terms"] == TERMS_TEXT
    assert fields["bank_details"] == ("\n".join(details) or None)


@pytest.mark.parametrize("empty_count", [1, 2, 4])
def test_empty_lines_in_the_bank_details(empty_count: int) -> None:
    empty = ("",) * empty_count
    changed = replace(PLAIN, bank=(BANK_LABEL, "Bank", *empty, "000"))

    assert read_fields(changed)["bank_details"] == "Bank\n000"


def test_neither_terms_nor_bank_details() -> None:
    fields = read_fields(replace(PLAIN, terms=(), bank=()))

    assert (fields["terms"], fields["bank_details"]) == (None, None)


def test_swapped_blocks_are_leftovers() -> None:
    changed = replace(PLAIN, terms=(BANK_LABEL, "Pay soon."), bank=("TERMS", "Bank"))

    assert list_leftovers(changed) == [BANK_LABEL, "Pay soon.", "TERMS", "Bank"]


def test_bank_details_over_the_terms_are_leftovers() -> None:
    over = ((70, 537, BANK_LABEL, 9), (70, 564.8, "000", 9))
    terms = ("TERMS", *LONG_TERMS[:5])
    changed = replace(PLAIN, terms=terms, bank=(), extra=over)

    assert {BANK_LABEL, "000"} <= set(list_leftovers(changed))


@pytest.mark.parametrize(
    "extra",
    [
        ((70, 615, "NOTES", 9), (70, 642, "Thanks", 9)),
        ((440, 640, "PAID", 9), (510, 640, "$5.00", 10)),
    ],
    ids=["third block", "row below the total"],
)
def test_more_text_at_the_end_is_a_leftover(extra: tuple[ExtraText, ...]) -> None:
    printed = [text for _, _, text, _ in extra]

    assert list_leftovers(replace(PLAIN, extra=extra)) == printed


def test_text_on_the_page_after_short_terms() -> None:
    terms = ("TERMS", *LONG_TERMS, None, "Stray")
    changed = replace(PLAIN, terms=terms, bank=(), room=40)

    assert list_leftovers(changed) == ["Stray"]


def test_bank_details_that_had_space_before() -> None:
    changed = replace(PLAIN, terms=("TERMS", *LONG_TERMS, None), room=100)

    assert list_leftovers(changed) == [BANK_LABEL, *BANK_TEXT.split("\n")]
