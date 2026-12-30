"""Tests of documents of szamlazz-hu in another language, so that only their places tell what the labels are."""

from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from checks import only
from made_szamlazz_hu import ENGLISH, MadeInvoice, MadeRow
from szamlazz_hu import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, read_incomplete, vary

if TYPE_CHECKING:
    from collections.abc import Mapping


NAME, _, TAX = PLAIN.seller
BUYER, _, BUYER_TAX = PLAIN.buyer
METHOD, ORDER, SUPPLY, ISSUE = PLAIN.details
MAIL, _ = PLAIN.contacts

# Made-up wordings of a language that the schema does not know.
OTHER_LANGUAGE: Mapping[str, str] = MappingProxyType(
    {
        "bank": "Savings:",
        "account": "Place of money:",
        "tax_number": "Tax code:",
        "phone": "Call:",
        "number": "Slip:",
        "buyer": "CLIENT:",
        "method": "Paid by:",
        "order": "Request:",
        "supply": "Done on:",
        "issue": "Written on:",
        "due": "Pay until:",
        "description": "What",
        "quantity": "Count",
        "unit_price": "Each",
        "net": "Before tax",
        "rate": "Tax",
        "vat": "Tax sum",
        "gross": "After tax",
        "continued": "(more on the next sheet)",
        "sums": "All:",
        "rate_line": "Tax",
        "total": "Whole:",
        "signature": "This slip needs no signature!",
        "mail": "Letters to:",
        "page": "Sheet",
    }
)
# Those of a document with one page. The tax number is the first, because a line with an unknown label can be in an address.
OTHERS = sorted(OTHER_LANGUAGE.keys() - {"tax_number", "continued"})
UNKNOWN = ("tax_number", *OTHERS)


def vary_foreign(words: Mapping[str, str] | None = None, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- as in `vary`
    """Changes a document whose labels are all unknown."""
    options = {"title": ("BILL",), **changes}
    return vary(words={**OTHER_LANGUAGE, **(words or {})}, **options)


def test_other_language_is_known_by_its_places() -> None:
    rates = (PLAIN.rates[0], ("Elsewhere:", "0"))
    foreign = vary_foreign(rates=rates, sentence="Sent by wire.")
    plain = read_fields(vary(rates=rates))
    # Nothing says what kind of document this is.
    plain.pop("kind")

    printed = {
        "title": "BILL",
        "electronic_note": "Sent by wire.",
        "signature_note": OTHER_LANGUAGE["signature"],
    }
    assert read_fields(foreign) == {**plain, **printed}
    warnings = list_warnings(foreign)
    assert set(warnings) == {"unknown_kind", "dates_by_order", "unknown_label"}
    assert warnings.count("unknown_kind") == 1


def test_order_alone_tells_the_dates_apart() -> None:
    warnings = read_complete(vary_foreign()).warnings
    message = {warning.code: warning.message for warning in warnings}["dates_by_order"]

    assert message.endswith("only their order tells the supply and the issue date apart.")


def test_sentence_that_changes_the_worth_is_printed() -> None:
    fields = read_fields(vary_foreign({"signature": "paid by a deposit"}, sentence="CANCELLED"))

    assert fields["electronic_note"] == "CANCELLED"
    assert fields["signature_note"] == "paid by a deposit"


def test_two_phones_in_a_line_leave_the_seller() -> None:
    seller = (*PLAIN.seller, "{phone} +31000000031 or +31000000099")
    answer = read_incomplete(vary_foreign(seller=seller))

    assert only(answer.leftovers).text == "Call: +31000000031 or +31000000099"
    assert answer.data["seller_tax_number"] == "30000031-3-31"


@pytest.mark.parametrize("name", UNKNOWN)
def test_every_unknown_label_is_named(name: str) -> None:
    start = f'"{OTHER_LANGUAGE[name]}'
    messages = [warning.message for warning in read_complete(vary_foreign()).warnings]

    assert any(message.startswith(start) for message in messages)


@pytest.mark.parametrize("name", OTHERS)
def test_one_unknown_label_means_something_else(name: str) -> None:
    text = OTHER_LANGUAGE[name]

    leftovers = list_leftovers(vary(words={name: text}))

    assert any(text in leftover for leftover in leftovers)


@pytest.mark.parametrize("name", ["buyer", "due", "method", "quantity", "bank", "number", "signature"])
def test_one_known_label_makes_the_others_unknown(name: str) -> None:
    changed = vary_foreign({name: ENGLISH[name]})

    assert list_leftovers(changed)


@pytest.mark.parametrize(
    "changes",
    [
        # In an unknown language, only the dates tell the details apart.
        {"details": (METHOD, ORDER, ISSUE)},
        {"details": (METHOD, SUPPLY)},
        {"due": None},
        {"words": {"supply": "Written on:"}},
        # Another label may mean anything.
        {"seller": (NAME, "Member: 7", TAX)},
        {"buyer": (BUYER, "Member: 7", BUYER_TAX)},
        {"contacts": ("{mail} kim@lanterns.example",)},
        {"contacts": ("Site: 7 Way", MAIL)},
        # The sums prove what the columns are.
        {"sums": ("3 170", "548", "3 740")},
        {
            "rows": (MadeRow(numbers=("2 pcs", "1 370", "548", "20%", "2 740", "3 288")),),
            "sums": ("548", "2 740", "3 288"),
            "rates": PLAIN.rates[:1],
            "total": "3 288 Ft",
        },
    ],
)
def test_other_language_needs_a_second_signal(changes: dict[str, Any]) -> None:
    assert list_leftovers(vary_foreign(**changes))


def test_foreign_without_an_order_number_is_read() -> None:
    fields = read_fields(vary_foreign(details=(METHOD, SUPPLY, ISSUE)))

    assert "order_number" not in fields
    assert fields["supply_date"] == "2031-02-03"


def test_product_of_zero_proves_nothing() -> None:
    # Every amount agrees, but nothing tells the columns apart.
    row = MadeRow(numbers=("2 pcs", "0", "0", "20%", "0", "0"))
    free: dict[str, Any] = {"rows": (row,), "sums": ("0", "0", "0"), "total": "0 Ft"}
    rates = (("{rate_line} 20 %:", "0"),)

    assert not list_warnings(vary(rates=rates, **free))
    assert "Count" in list_leftovers(vary_foreign(rates=rates, **free))
