"""Tests of the rows beside the buyer, and of the seller and the buyer of the documents of alza."""

from dataclasses import replace

import pytest
from alza import CREDIT, PLAIN, change_pair, list_leftovers, list_warnings, read_fields, vary
from made_alza import BANK, DATES, ENGLISH, ORIGINAL

ADDRESS, CONTACTS = PLAIN.paragraph
# These are only on some documents, or stand in a title that has tests of its own.
ELSEWHERE = frozenset(("title", "original_number", "original_date", "signature"))
# Without them the check does not find the header, or two headers would run into each other.
IN_HEADER = frozenset(
    ("code", "name", "quantity", "unit_price", "net", "vat", "vat_rate", "gross", "warranty", "summary_vat")
)


LABELS = sorted(ENGLISH.keys() - ELSEWHERE - IN_HEADER)


@pytest.mark.parametrize("word", LABELS)
def test_unknown_label_among_known_ones_is_left_over(word: str) -> None:
    label = "Late fee:" if ENGLISH[word].endswith(":") else "Late fee"

    leftovers = list_leftovers(vary(words={word: label}))

    assert any("Late fee" in leftover for leftover in leftovers)


@pytest.mark.parametrize(
    "word",
    [
        "original_number",
        "original_date",
    ],
)
def test_unknown_label_of_a_credit_note_is_left_over(word: str) -> None:
    words = {**CREDIT.words, word: "Late fee:"}

    assert "Late fee:" in list_leftovers(replace(CREDIT, words=words))


@pytest.mark.parametrize(
    ("word", "other"),
    [
        ("issue", "due"),
        ("supply", "issue"),
        ("due", "original_date"),
    ],
)
def test_label_at_another_place_is_left_over(word: str, other: str) -> None:
    label = ENGLISH[other]

    assert label in list_leftovers(vary(words={word: label}))


@pytest.mark.parametrize(
    ("word", "printed"),
    [
        ("issue", "06.10.2032"),
        ("issue", "2032.13.40"),
        ("issue", "2032.10.06 7"),
        ("supply", "2032.10.02 Paid"),
        ("due", "Paid"),
        ("received", "14.10.2032"),
        ("received", "2032-10-14"),
        ("method", "2032.10.06"),
        ("method", "Payment due:"),
        ("method", "Card Total: 7"),
        ("method", "77"),
    ],
)
def test_date_or_method_of_another_form_is_left_over(word: str, printed: str) -> None:
    assert printed in list_leftovers(vary(dates=change_pair(DATES, word, printed)))


@pytest.mark.parametrize(
    "printed",
    [
        "2032.09.17",
        "17.9.2032",
        "31.02.2032",
        "17.09.2032 7",
        "17/09/2032",
    ],
)
def test_original_date_has_its_own_order(printed: str) -> None:
    invoice = replace(CREDIT, details=change_pair(ORIGINAL, "original_date", printed))

    assert printed in list_leftovers(invoice)


@pytest.mark.parametrize(
    ("word", "printed"),
    [
        ("bank_name", "IBAN: 7"),
        ("bank_name", "77"),
        ("iban", "XX58 0000"),
        ("iban", "Paid"),
        ("currency", "EURO"),
        ("bic", "MADE"),
        ("bic", "SAMPLE58 7"),
        ("account", "58"),
        ("reference", "Paid"),
        ("reference", "70058 7"),
        ("reference", "2032.10.06"),
    ],
)
def test_detail_of_another_form_is_left_over(word: str, printed: str) -> None:
    assert printed in list_leftovers(vary(details=change_pair(BANK, word, printed)))


@pytest.mark.parametrize(
    ("changes", "leftover"),
    [
        ({"paragraph": (ADDRESS,)}, ADDRESS),
        ({"paragraph": (ADDRESS, CONTACTS.replace("+58", "x"))}, ", Phone: x0000000058"),
        ({"paragraph": (ADDRESS, f"{CONTACTS}, Fax: 7")}, CONTACTS),
        ({"paragraph": ("31 Invented Way,", CONTACTS)}, "31 Invented Way,"),
        ({"seller": "Total: 17"}, "Total: 17"),
        ({"buyer": ("Sample Placeholder", "7")}, "Sample Placeholder"),
        ({"buyer": ("Payment due:",)}, "Payment due:"),
        ({"address": ("Reference no.: 7",)}, "Reference no.: 7"),
        ({"place": ("Paid", "Windy Hill")}, "Paid"),
        ({"place": ("00731", "")}, "00731"),
        ({"buyer_tax": "{buyer_tax} Paid"}, "Tax no.: Paid"),
        ({"buyer_vat": "{buyer_vat} XX73100731 7"}, "VAT reg. no.: XX73100731 7"),
        ({"email": "{email} sample"}, "E-mail: sample"),
        ({"phone": "{phone} 58"}, "Phone: 58"),
    ],
)
def test_party_of_another_form_is_left_over(changes: dict[str, object], leftover: str) -> None:
    printed = leftover.format_map(ENGLISH)

    leftovers = list_leftovers(vary(**changes))

    assert any(printed in text for text in leftovers)


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_address_moves_the_rows_below_it(count: int) -> None:
    address = ("7 Made-up Road", "Back door", "Second floor", "Ring twice")[:count]

    fields = read_fields(vary(address=address))

    assert fields["buyer_address"] == "\n".join(address)
    assert fields["buyer_vat_number"] == "XX73100731"
    assert fields["buyer_phone"] == "+58000000731"


@pytest.mark.parametrize(
    ("page", "left", "top", "text"),
    [
        (1, 300, 20, "Paid"),
        (1, 110, 130.2, "Paid"),
        (1, 190, 142.2, "7"),
        (1, 182.5, 142.2, "7"),
        (1, 15.9, 171, "Paid"),
        (1, 430, 147.4, "7"),
        (1, 305.1, 240, "7"),
        (1, 400, 260.7, "7"),
        (1, 300, 790, "Paid"),
        (2, 15.9, 8, "Paid"),
        (2, 15.9, 60, "Paid"),
        (2, 300, 804.5, "7"),
    ],
)
def test_stray_text_is_never_read(page: int, left: float, top: float, text: str) -> None:
    leftovers = list_leftovers(vary(extra=((page, left, top, text),)))

    assert any(text in leftover for leftover in leftovers)


@pytest.mark.parametrize(
    "changes",
    [
        {"buyer_registration": "{buyer_registration} 73-00-0007317"},
        {"buyer_tax": "{buyer_tax} 73100731-1-737"},
        {"buyer_tax": "{buyer_tax} 73100731-1-73Paid"},
        {"buyer_tax": "{buyer_tax} 731/007/31731"},
        {"buyer_vat": "{buyer_vat} XX731007317"},
        {"phone": "{phone} 0731 7317317"},
        {"place": ("WH7 3AB", "Windy Hill")},
        {"paragraph": (ADDRESS.replace("-2-58", "-2-587"), CONTACTS)},
        {"details": change_pair(BANK, "iban", "XX580000000000000000000000587")},
        {"details": change_pair(BANK, "reference", "700587")},
    ],
)
def test_number_of_an_unusual_form_causes_a_warning(changes: dict[str, object]) -> None:
    assert list_warnings(vary(**changes)) == ["unusual_number"]


def test_unknown_number_in_an_address_causes_a_warning() -> None:
    assert list_warnings(vary(address=("7 Made-up Road", "Customs no.: 73100731"))) == ["labelled_line_in_text"]
    assert "73100731-1-73" in list_leftovers(vary(address=("7 Made-up Road", "73100731-1-73")))


def test_name_that_just_does_not_fit_goes_on_below() -> None:
    # With the first word of the next line, this one would be less than a point too wide.
    names = ("Paper Kite String Reel Knot Tail Paper Reel String String String", "Wind and Hill")

    fields = read_fields(vary(buyer=names))

    assert fields["buyer_name"] == "\n".join(names)


def test_seller_goes_on_below_an_almost_full_line() -> None:
    # With the first word of the next line, this one would be about 557 points wide.
    address = ADDRESS.replace("Third Floor on the Left", "Third Floor, Left")

    assert read_fields(vary(paragraph=(address, CONTACTS)))["seller_phone"] == "+580000000058"
