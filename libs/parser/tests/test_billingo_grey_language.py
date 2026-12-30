"""Tests of documents of the older design of billingo in another language, so that only their places tell what the labels are."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from billingo_grey import KITE, PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo_grey import CODE_ROW, ENGLISH, SANS, SERIF, MadeInvoice

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_billingo_grey import Sizes

# Made-up wordings of a language that the schema does not know.
OTHER_LANGUAGE: Mapping[str, str] = MappingProxyType(
    {
        "seller": "FROM",
        "buyer": "CLIENT",
        "tax_number": "TAX CODE:",
        "registration": "REGISTER:",
        "eu_tax_number": "UNION CODE:",
        "account": "PLACE OF MONEY:",
        "bank": "BANK TITLE:",
        "issue": "WRITTEN ON :",
        "supply": "DONE ON:",
        "due": "PAY UNTIL:",
        "method": "PAID BY:",
        "description": "WHAT",
        "quantity": "COUNT",
        "unit_price": "EACH",
        "net": "BEFORE TAX",
        "rate": "TAX",
        "gross": "AFTER TAX",
        "net_total": "ALL BEFORE TAX:",
        "rate_line": "TAX:",
        "total": "WHOLE:",
        "comment": "REMARK",
        "page": "SHEET",
    }
)
OTHERS = sorted(OTHER_LANGUAGE)
# Other languages have these words too.
TELLING = sorted(OTHER_LANGUAGE.keys() - {"page", "bank", "description"})
# The two that every language has.
SHARED = ("iban", "swift")
TAX_ROW, COMPANY_ROW, _, ACCOUNT_ROW = PLAIN.seller[:4]
IBAN_ROW, BANK_ROW, SWIFT_ROW = PLAIN.seller[4:]
ISSUE, SUPPLY, DUE, METHOD = PLAIN.details
EMPTY = ("", "")


# The unit price and the net price are the other way round.
SWAPPED = replace(KITE, numbers=("3 pcs", "8 152,05 Ft", "2 717,35 Ft", "20%", "9 782,46 Ft"))


def vary_foreign(words: Mapping[str, str] | None = None, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- as in `vary`
    """Changes a document whose labels are all unknown."""
    options = {"title": "BILL", **changes}
    return vary(words={**OTHER_LANGUAGE, **(words or {})}, **options)


def test_other_language_is_known_by_its_places() -> None:
    foreign = vary_foreign()
    plain = read_fields(PLAIN)
    # Nothing says what kind of document this is.
    plain.pop("kind")

    assert read_fields(foreign) == {**plain, "title": "BILL"}
    warnings = list_warnings(foreign)
    assert warnings.count("unknown_kind") == 1
    assert warnings.count("unknown_label") == len(warnings) - 2


@pytest.mark.parametrize("name", OTHERS)
def test_every_unknown_label_is_named(name: str) -> None:
    start = f'"{OTHER_LANGUAGE[name]}"'
    messages = [warning.message for warning in read_complete(vary_foreign()).warnings]

    assert any(message.startswith(start) for message in messages)


@pytest.mark.parametrize("name", OTHERS)
def test_one_unknown_label_means_something_else(name: str) -> None:
    text = OTHER_LANGUAGE[name]
    leftovers = list_leftovers(vary(words={name: text}))

    assert any(text in leftover for leftover in leftovers)


@pytest.mark.parametrize("name", TELLING)
def test_one_known_label_makes_the_others_unknown(name: str) -> None:
    assert list_leftovers(vary_foreign({name: ENGLISH[name]}))


@pytest.mark.parametrize("sizes", [SANS, SERIF])
def test_earlier_states_are_read(sizes: Sizes) -> None:
    address = (*PLAIN.buyer_address, "90000039-3-39")
    foreign = vary_foreign(buyer_address=address, buyer=(), sizes=sizes)

    assert read_fields(foreign) == read_fields(vary_foreign())


def test_person_with_a_business_has_another_number() -> None:
    fields = read_fields(vary_foreign(seller=(TAX_ROW, ("LICENCE:", "30000031"), ACCOUNT_ROW)))

    assert fields["seller_registration_number"] == "30000031"


@pytest.mark.parametrize(
    "changes",
    [
        # In an unknown language, only all four details tell which is which.
        {"details": (ISSUE, EMPTY, DUE, METHOD)},
        {"details": (ISSUE, SUPPLY, DUE, EMPTY)},
        {"details": (EMPTY, SUPPLY, DUE, METHOD)},
        {"details": (ISSUE, SUPPLY, METHOD, DUE)},
        {"details": (ISSUE, METHOD, DUE, SUPPLY)},
        {"details": (ISSUE, SUPPLY, DUE, ("PAID ON:", "2031. 02. 05."))},
        {"words": {"supply": "WRITTEN ON :"}},
        # Another label may mean anything.
        {"seller": (("CUSTOMER:", "30000031"), ACCOUNT_ROW)},
        {"seller": (TAX_ROW, ("MEMBER:", "31"), ACCOUNT_ROW)},
        {"seller": (("PHONE:", "+31 000"),)},
        {"seller": (COMPANY_ROW, TAX_ROW)},
        {"seller": (TAX_ROW, BANK_ROW)},
        {"seller": (TAX_ROW, ("TAX CODE:", "31-30-000031"))},
        {"seller": (TAX_ROW, ("OTHER:", "30000099-3-31"))},
        {"buyer": (("MEMBER:", "31"),)},
        {"seller_address": ("Sample City", "Member: 7")},
        {"words": {"buyer": "FROM"}},
        {"words": {"gross": "BEFORE TAX"}},
        {"words": {"net_total": "WHOLE:"}},
        # The sums prove what the columns are.
        {"net_total": "8 764 Ft"},
        {"rates": PLAIN.rates[:1]},
        {"rates": ()},
        {"rows": (SWAPPED, CODE_ROW)},
    ],
)
def test_other_language_needs_a_second_signal(changes: dict[str, Any]) -> None:
    assert list_leftovers(vary_foreign(**changes))


@pytest.mark.parametrize("shared", SHARED)
def test_shared_label_tells_no_language(shared: str) -> None:
    foreign = vary_foreign(seller=(IBAN_ROW, SWIFT_ROW))

    messages = [warning.message for warning in read_complete(foreign).warnings]
    assert ENGLISH[shared] not in " ".join(messages)
    assert read_fields(foreign)["iban"] == IBAN_ROW[1]


def test_order_of_the_dates_is_a_warning_of_its_own() -> None:
    warnings = read_complete(vary_foreign()).warnings
    messages = [warning.message for warning in warnings if warning.code == "dates_by_order"]
    labels = [OTHER_LANGUAGE[name] for name in ("issue", "supply", "due")]

    assert len(messages) == 1
    assert all(label in messages[0] for label in labels)
    assert "dates_by_order" not in list_warnings(PLAIN)


def test_rows_without_a_price_prove_no_column() -> None:
    nothing = replace(KITE, numbers=("0 pcs", "2 717,35 Ft", "0 Ft", "20%", "0 Ft"))
    changes: dict[str, Any] = dict.fromkeys(("net_total", "total"), "0 Ft")
    changes |= {"rows": (nothing,), "rates": (("20% {rate_line}", "0 Ft"),)}

    assert not list_warnings(vary(**changes))
    assert list_leftovers(vary_foreign(**changes))


@pytest.mark.parametrize("stamp", ["CANCELLED", "ANNULLED"])
def test_words_that_change_the_worth_are_returned(stamp: str) -> None:
    line = "Settled by a deposit"
    changed = vary_foreign(stamp=stamp, comment=(line,))
    fields = read_fields(changed)

    assert (fields["stamp"], fields["comment"]) == (stamp, line)
    assert list_warnings(changed).count("unknown_message") == 2


def test_unknown_label_in_a_comment_is_a_warning() -> None:
    assert "labelled_line_in_text" in list_warnings(vary_foreign(comment=("Late fee: 7",)))


def test_number_of_another_document_is_in_the_comment() -> None:
    line = "Made from the offer KIT / 000007"
    fields = read_fields(vary_foreign(comment=(line,)))

    assert fields["comment"] == line
    assert "other_document_number" not in fields
