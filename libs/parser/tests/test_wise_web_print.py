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
# Where a browser really prints them: from margin to margin, where the invoice has no text.
PRINTED_ON = (24, 20, "27/12/2026, 10:15", 8)
TITLE = (240, 20, "Invoice A-17", 8)
PRINTED_IN = (24, 830, ADDRESS, 8)
NUMBER = (560, 830, "{number}/{count}", 8)
ONLY_A_TIME = "Overdue 10:15 pay 500 USD now"
TEXT_AND_DATE = "Overdue since 27/12/2026, 10:15"
IN_MARGIN = (PRINTED_ON, TITLE, PRINTED_IN, NUMBER)
TWO_PAGES = (
    MadeInvoice(buyer=("Sample Buyer Inc.", None, "1 Example Street")),
    MadeInvoice(items=(CHAIR, None, CUSHION)),
    MadeInvoice(items=(CHAIR, None, ("in red",), CUSHION)),
    MadeInvoice(terms=("TERMS", *("Pay soon.",) * 20, None, "Pay in full.")),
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


@pytest.mark.parametrize("scale", [0.8, 1])
@on_any_page
def test_lines_in_the_margin_are_variable_text(invoice: MadeInvoice, scale: float) -> None:
    printed = read_complete(replace(invoice, added=IN_MARGIN, scale=scale))

    pages = ["1/1"] if invoice is PLAIN else ["1/2", "2/2"]
    header = ["27/12/2026, 10:15 Invoice A-17" for _ in pages]
    footer = [f"{ADDRESS} {page}" for page in pages]
    texts = {part.name: part.text.split("\n") for part in printed.variable_texts}
    assert texts == {"browser_header": header, "browser_footer": footer}
    assert printed.data == read_complete(invoice).data


@pytest.mark.parametrize(
    ("unclear", "expected"),
    [
        (((24, 20, "Draft of today", 8), TITLE, PRINTED_IN, NUMBER), ["Draft of today", "Invoice A-17"]),
        (((24, 20, ONLY_A_TIME, 8), TITLE, PRINTED_IN, NUMBER), [ONLY_A_TIME, "Invoice A-17"]),
        (((24, 20, TEXT_AND_DATE, 8), TITLE, PRINTED_IN, NUMBER), [TEXT_AND_DATE, "Invoice A-17"]),
        ((*IN_MARGIN, (450, 20, "Draft", 8)), ["27/12/2026, 10:15", "Invoice A-17", "Draft"]),
        ((PRINTED_ON, (240, 20, "Draft", 10), PRINTED_IN, NUMBER), ["27/12/2026, 10:15", "Draft"]),
        ((PRINTED_ON, TITLE, (24, 830, "Pay soon", 8), NUMBER), ["Pay soon", "1/1"]),
        ((PRINTED_ON, TITLE, PRINTED_IN, (300, 830, "1/1", 8)), [ADDRESS, "1/1"]),
    ],
    ids=[
        "no time",
        "only a time",
        "text before the date",
        "third part",
        "other size",
        "no address",
        "number in the text",
    ],
)
def test_unclear_line_in_the_margin_is_a_leftover(unclear: tuple[ExtraText, ...], expected: list[str]) -> None:
    changed = replace(PLAIN, added=unclear)

    assert list_leftovers(changed) == expected


@pytest.mark.parametrize("printed", ["12/27/26, 9:15 PM", "2026-12-27, 10:15:30 a. m.", "27. 12. 2026. 10:15"])
def test_date_in_the_language_of_the_browser(printed: str) -> None:
    printed_on = (24, 20, printed, 8)
    changed = replace(PLAIN, added=(printed_on, TITLE, PRINTED_IN, NUMBER))

    header, _ = read_complete(changed).variable_texts
    assert header.text == f"{printed} Invoice A-17"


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
