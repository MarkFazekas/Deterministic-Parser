"""Tests of made-up invoices like Invoice / Wise Web as a browser prints them: with its own lines, scaled or resized."""

from dataclasses import replace

import pytest
from made_invoices import ExtraText, MadeInvoice
from wise_web import PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

ADDRESS = "https://invoice.example/print"
CHAIR, CUSHION = PLAIN.items
BANK_LABEL = "BANK ACCOUNT DETAILS"
# The left edge, the baseline, the text and its size. Only their place tells that they are not of the invoice.
PRINTED_AT = (54, 20, "27/12/2026, 10:15", 10)
PRINTED_FROM = (54, 830, ADDRESS, 10)
HEADER = (PRINTED_AT, (240, 20, "Invoice A-17", 10))
FOOTER = (PRINTED_FROM, (520, 830, "{number}/{count}", 10))
TWO_PAGES = (
    MadeInvoice(buyer=("Sample Buyer Inc.", None, "1 Example Street")),
    MadeInvoice(items=(CHAIR, None, CUSHION)),
    MadeInvoice(items=(CHAIR, None, ("in red",), CUSHION)),
    MadeInvoice(terms=("TERMS", "Pay soon.", None, "Pay in full.")),
    MadeInvoice(bank=(BANK_LABEL, "Example Bank", None, "Account number: 000")),
)
BREAKS = ("buyer", "items", "description", "terms", "bank details")
on_two_pages = pytest.mark.parametrize("invoice", TWO_PAGES, ids=BREAKS)
PAGE_NUMBERS = ("{number}/{count}", "{number} of {count}", "Page {number} of {count}")
ANY_PAGES = (PLAIN, *TWO_PAGES)
on_any_page = pytest.mark.parametrize("invoice", ANY_PAGES, ids=("one page", *BREAKS))


def fill_in(text: str, number: int, count: int) -> str:
    return text.format(number=number, count=count)


def fit_to_text(left: float, baseline: float, text: str, size: float, scale: float) -> ExtraText:
    """Keeps a line at the left edge and in the size of the text of the invoice when that is scaled."""
    return left * scale, baseline, text, size * scale


@pytest.mark.parametrize("scale", [0.3, 0.8])
@on_any_page
def test_scale_changes_no_data(invoice: MadeInvoice, scale: float) -> None:
    scaled = replace(invoice, scale=scale)

    assert read_fields(scaled) == read_fields(invoice)


@pytest.mark.parametrize("scale", [0.8, 1])
@on_any_page
def test_lines_of_a_browser_are_leftovers(invoice: MadeInvoice, scale: float) -> None:
    lines = HEADER + FOOTER
    added = [fit_to_text(*line, scale) for line in lines]

    partial = read_incomplete(replace(invoice, added=tuple(added), scale=scale))

    count = 1 if invoice is PLAIN else 2
    pages = range(1, count + 1)
    texts = [line[2] for line in lines]
    expected = [fill_in(text, number, count) for number in pages for text in texts]
    assert [leftover.text for leftover in partial.leftovers] == expected
    complete = read_complete(invoice)
    # Partial data leaves out the empty fields.
    filled = complete.data.model_dump(mode="json", exclude_none=True)
    assert partial.model_dump(mode="json")["data"] == filled


@pytest.mark.parametrize("footer", PAGE_NUMBERS)
def test_page_number_tells_a_footer(footer: str) -> None:
    line = (54, 830, footer, 10)
    changed = replace(PLAIN, added=(line,))

    assert list_leftovers(changed) == [fill_in(footer, 1, 1)]


def test_other_numbers_are_data() -> None:
    changed = replace(PLAIN, bank=(BANK_LABEL, "Example Bank", "Account 1/2"))

    assert read_fields(changed)["bank_details"] == "Example Bank\nAccount 1/2"


@on_two_pages
@pytest.mark.parametrize("line", [PRINTED_AT, PRINTED_FROM], ids=["header", "footer"])
def test_line_on_every_page_is_a_leftover(invoice: MadeInvoice, line: ExtraText) -> None:
    _, _, text, _ = line
    changed = replace(invoice, added=(line,))

    assert list_leftovers(changed) == [text, text]


@pytest.mark.parametrize("baseline", [660, 700, 755, 830])
def test_line_far_below_the_bank_details_is_a_leftover(baseline: float) -> None:
    line = (54, baseline, ADDRESS, 10)
    changed = replace(PLAIN, added=(line,))

    assert list_leftovers(changed) == [ADDRESS]


@pytest.mark.parametrize("empty_count", [0, 1, 2, 4])
def test_empty_lines_in_the_bank_details(empty_count: int) -> None:
    empty = ("",) * empty_count
    changed = replace(PLAIN, bank=(BANK_LABEL, "Example Bank", *empty, "Account number: 000"))

    assert read_fields(changed)["bank_details"] == "Example Bank\nAccount number: 000"


@pytest.mark.parametrize("unit_cost_right", [300, 345, 395, 425])
def test_width_of_the_page(unit_cost_right: float) -> None:
    changed = replace(PLAIN, unit_cost_right=unit_cost_right)

    assert read_fields(changed) == read_fields(PLAIN)


def test_long_terms_on_a_wide_page() -> None:
    sentence = "Payment is due within 15 days after the date of this invoice, in full."
    changed = replace(PLAIN, unit_cost_right=300, terms=("TERMS", sentence))

    assert read_fields(changed)["terms"] == sentence
