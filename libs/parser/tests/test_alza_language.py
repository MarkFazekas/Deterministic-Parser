"""Tests of documents of alza in another language, so that only their places tell what the labels are."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from alza import CREDIT, PLAIN, change_number, change_pair, list_leftovers, list_warnings, read_fields, vary
from made_alza import DATES, ORIGINAL, PRICE_CUT, MadeInvoice, MadeRow

if TYPE_CHECKING:
    from collections.abc import Mapping

# Made-up wordings of a language that the schema does not know.
OTHER_LANGUAGE: Mapping[str, str] = MappingProxyType(
    {
        "title": "Bill",
        "subtitle": "Card of promises",
        "seller": "From:",
        "seller_registration": "Court book entry:",
        "seller_tax": "Tax code:",
        "seller_vat": "Union tax code:",
        "website": "Pages:",
        "contact": "Ask us:",
        "seller_phone": "Call:",
        "kind": "Sort of paper:",
        "issue": "Written on:",
        "supply": "Done on:",
        "due": "Pay until:",
        "received": "Handed over on",
        "method": "Paid by:",
        "bank": "Place of money:",
        "bank_name": "Vault:",
        "iban": "World account:",
        "currency": "Coins:",
        "bic": "Vault code:",
        "account": "Home account:",
        "original_number": "First bill:",
        "original_date": "First bill written on:",
        "reference": "Request:",
        "buyer": "Client:",
        "buyer_registration": "Court book entry:",
        "buyer_tax": "Tax code:",
        "buyer_vat": "Union code:",
        "email": "Letters:",
        "phone": "Call:",
        "code": "Sign",
        "name": "What",
        "quantity": "No.",
        "unit_price": "Each",
        "net": "Before",
        "vat": "Tax",
        "vat_rate": "Tax%",
        "gross": "After",
        "warranty": "Promise",
        "gross_total": "All:",
        "summary": "Taxes in",
        "rounding": "Made even:",
        "total": "To hand over:",
        "summary_rate": "Share",
        "summary_net": "Before",
        "summary_vat": "Tax",
        "erasure": "Wipe signs:",
        "identifiers": "Signs of things:",
        "signature": "Name of the client",
        "offer": "Sort of help:",
        "until": "Until",
        "mark": "Safety sign",
        "page": "sheet",
        "page_of": "out of",
        "page_count": "all:",
        "printed_by": "Made with:",
    }
)
# The net price and the price with VAT have changed their places.
SWAPPED = MadeRow(numbers=("2", "1 500,00", "3 600,00", "600,00", "20", "3 000,00", "24"))
# Many languages have these words, so they do not tell the language.
SHARED = MappingProxyType({"website": "Web:", "email": "E-mail:", "bank_name": "Bank:", "iban": "IBAN:"})


def translate(invoice: MadeInvoice, **words: str) -> MadeInvoice:
    """Changes a document whose labels are all unknown."""
    return replace(invoice, words={**OTHER_LANGUAGE, **words})


@pytest.mark.parametrize(
    "invoice",
    [
        PLAIN,
        CREDIT,
    ],
)
def test_other_language_is_known_by_its_places(invoice: MadeInvoice) -> None:
    plain = read_fields(invoice)
    # Nothing says what kind of document this is.
    plain.pop("kind")
    title = {"title": OTHER_LANGUAGE["title"], "subtitle": OTHER_LANGUAGE["subtitle"]}

    foreign = translate(invoice)

    assert read_fields(foreign) == {**plain, **title}
    assert set(list_warnings(foreign)) == {"unknown_kind", "dates_by_order", "unknown_label"}


def test_words_of_many_languages_tell_nothing() -> None:
    assert "unknown_label" in list_warnings(translate(PLAIN, **SHARED))


@pytest.mark.parametrize(
    "words",
    [
        {"due": "Payment due:"},
        {"total": "Rounding:"},
        {"title": "Credit note"},
    ],
)
def test_single_known_label_makes_the_others_leftovers(words: dict[str, str]) -> None:
    assert OTHER_LANGUAGE["seller"] in list_leftovers(translate(PLAIN, **words))


def test_label_with_a_digit_is_left_over() -> None:
    assert "Pay in 7 days:" in list_leftovers(translate(PLAIN, due="Pay in 7 days:"))


@pytest.mark.parametrize(
    "changes",
    [
        {"total": "3 310,00 HUF"},
        {"rates": (("20 %", "2 750,00", "551,00"),)},
        {"rows": (MadeRow(numbers=change_number(1, "1 501,00")), PRICE_CUT)},
        {"rows": (SWAPPED, PRICE_CUT)},
        # Zeros prove nothing.
        {"rows": (), "rates": (), "gross_total": "0,00 HUF", "total": "0,00 HUF"},
    ],
)
def test_sums_must_prove_unknown_headers(changes: dict[str, object]) -> None:
    leftovers = list_leftovers(translate(vary(**changes)))

    assert {OTHER_LANGUAGE["net"], OTHER_LANGUAGE["total"]} <= set(leftovers)


def test_orders_of_the_dates_are_never_mixed_up() -> None:
    dates = change_pair(DATES, "supply", "02.10.2032")
    assert "02.10.2032" in list_leftovers(translate(vary(dates=dates)))
    details = change_pair(ORIGINAL, "original_date", "2032.09.17")
    assert "2032.09.17" in list_leftovers(translate(replace(CREDIT, details=details)))
