"""Tests of the blue design of billingo in another language, so that only the places tell what they are."""

from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from billingo_blue import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo import MadeRow
from made_billingo_blue import CODE_ROW, ENGLISH, MadeInvoice

if TYPE_CHECKING:
    from collections.abc import Mapping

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
TELLING = sorted(OTHER_LANGUAGE.keys() - {"page", "bank", "description", "comment"})
# The two that every language has.
SHARED = ("iban", "swift")
TAX_ROW, COMPANY_ROW, _, ACCOUNT_ROW = PLAIN.seller[:4]
IBAN_ROW, BANK_ROW, SWIFT_ROW = PLAIN.seller[4:]
ISSUE, SUPPLY, DUE, METHOD = PLAIN.details

# The unit price and the net price are the other way round.
SWAPPED = MadeRow(numbers=("4 pcs", "7 276 Ft", "1 819 Ft", "15%", "8 367 Ft"))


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


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        ("PROFORMA", "proforma"),
        ("PROFORMA BILL", None),
    ],
)
def test_title_of_a_proforma_tells_no_language(title: str, kind: str | None) -> None:
    """Many languages have this word, so the other labels stay unknown."""
    fields = read_fields(vary_foreign(title=title, number=("LAN / 000017",)))

    assert fields["title"] == title
    assert fields.get("kind") == kind


def test_heading_of_the_comment_tells_no_language() -> None:
    fields = read_fields(vary_foreign({"comment": "COMMENT"}))

    assert fields["comment"] == "Keep the glass dry."


def test_known_date_of_a_proforma_tells_the_language() -> None:
    assert list_leftovers(vary_foreign({"issue": "PROFORMA DATE:"}))


def test_person_with_a_business_has_another_number() -> None:
    fields = read_fields(vary_foreign(seller=(TAX_ROW, ("LICENCE:", "70000017"), ACCOUNT_ROW)))

    assert fields["seller_registration_number"] == "70000017"


@pytest.mark.parametrize(
    "changes",
    [
        # In an unknown language, only all four details tell which is which.
        {"details": (ISSUE, None, DUE, METHOD)},
        {"details": (ISSUE, SUPPLY, DUE, None)},
        {"details": (ISSUE, SUPPLY, METHOD, DUE)},
        {"details": (ISSUE, METHOD, DUE, SUPPLY)},
        {"words": {"supply": "WRITTEN ON :"}},
        # Another label may mean anything.
        {"seller": (("CUSTOMER:", "70000017"), ACCOUNT_ROW)},
        {"seller": (TAX_ROW, ("MEMBER:", "17"), ACCOUNT_ROW)},
        {"seller": (("PHONE:", "+17 000"),)},
        {"seller": (COMPANY_ROW, TAX_ROW)},
        {"seller": (TAX_ROW, BANK_ROW)},
        {"seller": (TAX_ROW, ("TAX CODE:", "17-70-000017"))},
        {"seller": (TAX_ROW, ("OTHER:", "70000099-7-17"))},
        {"buyer_address": ("Test Harbour", "MEMBER: 17")},
        {"seller_address": ("Sample Harbour", "Member: 7")},
        {"words": {"buyer": "FROM"}},
        {"words": {"gross": "BEFORE TAX"}},
        {"words": {"net_total": "WHOLE:"}},
        # The sums prove what the columns are.
        {"net_total": "7 650 Ft"},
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
    nothing = MadeRow(numbers=("0 pcs", "1 819 Ft", "0 Ft", "15%", "0 Ft"))
    changes: dict[str, Any] = dict.fromkeys(("net_total", "total"), "0 Ft")
    changes |= {"rows": (nothing,), "rates": (("15% {rate_line}", "0 Ft"),)}

    assert not list_warnings(vary(**changes))
    assert list_leftovers(vary_foreign(**changes))


@pytest.mark.parametrize("stamp", ["CANCELLED", "ANNULLED"])
def test_words_that_change_the_worth_are_returned(stamp: str) -> None:
    line = "Settled by a deposit"
    changed = vary_foreign(stamp=stamp, comment=(line,))
    fields = read_fields(changed)

    assert (fields["stamp"], fields["comment"]) == (stamp, line)
    assert list_warnings(changed).count("unknown_message") == 2
