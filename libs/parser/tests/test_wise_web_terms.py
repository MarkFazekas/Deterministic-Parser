"""Tests of the terms and the bank details of Invoice / Wise Web, with made-up invoices."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from wise_web import PLAIN, list_leftovers, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_invoices import ExtraText, MadeInvoice

LONG_TERMS = tuple(f"{number}. Sample terms." for number in range(1, 21))
LONG = replace(PLAIN, terms=("TERMS", *LONG_TERMS))
WITHOUT_TERMS = replace(PLAIN, terms=())
KNOWN_WORDING = (*LONG_TERMS, "BANK ACCOUNT DETAILS", "are sent by mail")


@pytest.mark.parametrize(
    "terms",
    [LONG_TERMS, (*LONG_TERMS, None, "Last line"), ("Short terms",)],
    ids=["below the total", "on the next page", "beside the totals"],
)
def test_bank_details_end_the_terms(terms: tuple[str | None, ...]) -> None:
    fields = read_fields(replace(PLAIN, terms=("TERMS", *terms)))

    assert fields["terms"] == "\n".join(filter(None, terms))
    assert fields["bank_details"] == "Example Bank\nAccount number: 000"


def test_bank_details_without_terms() -> None:
    fields = read_fields(WITHOUT_TERMS)

    assert fields["terms"] is None
    assert fields["bank_details"] == "Example Bank\nAccount number: 000"


def test_terms_without_bank_details() -> None:
    fields = read_fields(replace(LONG, bank=()))

    assert fields["terms"] == "\n".join(LONG_TERMS)


@pytest.mark.parametrize("plain", [WITHOUT_TERMS, PLAIN, LONG])
def test_unknown_heading_is_a_leftover(plain: MadeInvoice) -> None:
    changed = replace(plain, bank=("Thank you", "See you soon"))

    assert list_leftovers(changed) == ["Thank you", "See you soon"]


@pytest.mark.parametrize("bank", [PLAIN.bank, ()], ids=["with bank details", "without"])
def test_terms_may_have_the_wording_of_the_label_below(bank: tuple[str, ...]) -> None:
    changed = replace(PLAIN, terms=("TERMS", *KNOWN_WORDING), bank=bank)

    assert read_fields(changed)["terms"] == "\n".join(KNOWN_WORDING)


def test_two_possible_headings_are_leftovers() -> None:
    second = ((54, 620, "BANK ACCOUNT DETAILS", 10), (54, 637, "Old Bank", 10))
    leftovers = list_leftovers(replace(PLAIN, extra=second))

    assert leftovers == [*PLAIN.bank, "BANK ACCOUNT DETAILS", "Old Bank"]


def test_text_far_below_the_terms_is_a_leftover() -> None:
    assert list_leftovers(replace(LONG, bank=("Thank you",))) == ["Thank you"]


@pytest.mark.parametrize("baseline", [385, 480], ids=["beside the totals", "below the total"])
def test_text_where_terms_are_missing_is_a_leftover(baseline: float) -> None:
    extra = (54, baseline, "Thank you", 10)
    changed = replace(WITHOUT_TERMS, extra=(extra,))

    assert list_leftovers(changed) == ["Thank you"]


@pytest.mark.parametrize("plain", [PLAIN, LONG], ids=["beside the label", "beside the terms"])
def test_text_right_of_the_terms_is_a_leftover(plain: MadeInvoice) -> None:
    extra = (440, 511, "AMOUNT DUE US$ 5", 10)

    assert "AMOUNT DUE US$ 5" in list_leftovers(replace(plain, extra=(extra,)))


@pytest.mark.parametrize("start", [525, 530.5], ids=["over each other", "half a line lower"])
def test_terms_over_the_bank_details_are_leftovers(start: float) -> None:
    # The original generator draws the bank details at a fixed place.
    baselines = [start + 11.5 * line for line in range(6)]
    bank = tuple((54, baseline, "Bank line", 10) for baseline in baselines)
    answer = read_incomplete(replace(LONG, bank=(), extra=bank))

    assert "Bank line" not in str(answer.data)


# The original generator draws the bank details at a fixed place, whatever the terms are.
FIXED_LABEL = (54, 511, "BANK ACCOUNT DETAILS", 10)
FIXED_TEXT = (54, 528, "Example Bank", 10)
NEAR = replace(PLAIN, terms=LONG.terms[:15], bank=())
FAR = replace(PLAIN, terms=LONG.terms[:14], bank=())


@pytest.mark.parametrize("label", [FIXED_LABEL, (54, 511, "PAY INTO", 10)])
@pytest.mark.parametrize("text", [FIXED_TEXT, (54, 539.5, "Example Bank", 10)])
def test_terms_that_nearly_reach_the_bank_details(label: ExtraText, text: ExtraText) -> None:
    # Their last line is 18.5 points above the label.
    changed = replace(NEAR, extra=(label, text))

    assert list_leftovers(changed) == [label[2], "Example Bank"]


def test_terms_that_end_well_above_the_bank_details() -> None:
    fields = read_fields(replace(FAR, extra=(FIXED_LABEL, FIXED_TEXT)))

    assert fields["terms"] == "\n".join(LONG_TERMS[:13])
    assert fields["bank_details"] == "Example Bank"
