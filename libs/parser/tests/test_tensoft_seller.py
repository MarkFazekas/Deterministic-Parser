"""Tests of Invoice / TenSoft: the lines with a label in the two boxes."""

import re
from typing import TYPE_CHECKING, Any

import pytest
from tensoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    find_messages,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_contact,
)

if TYPE_CHECKING:
    from made_tensoft import MadeInvoice


def test_seller() -> None:
    fields = read_fields(PLAIN)

    expected = {
        "seller_name": "Paper Kite Test Ltd.",
        "seller_address": "00081 Sample Town\n8 Invented Lane",
        "seller_tax_number": "00000081-0-00",
        "seller_phone": "+00 555 0181",
        "bank_account": "00000000-00000081-00000000",
        "iban": "XX-00-00000000-00000081-00000000",
        "seller_email": "kites@example.com",
        "seller_website": "kites.example.com",
    }
    assert fields == {**fields, **expected}


@BOTH
def test_empty_boxes(invoice: MadeInvoice) -> None:
    empty = vary(
        invoice,
        **dict.fromkeys(("seller_names", "seller_address", "seller_contacts", "buyer_names", "buyer_address"), ()),
        **dict.fromkeys(("seller_tax", "buyer_tax"), ""),
    )

    names = " ".join(read_fields(empty))
    assert not re.search("seller|buyer|bank|iban", names)
    assert list_warnings(empty) == ["part_missing"]


@pytest.mark.parametrize(
    ("changes", "part"),
    [
        ({"seller_address": ()}, "address of the seller"),
        ({"seller_tax": ""}, "tax number of the seller"),
        ({"buyer_address": ()}, "address of the buyer"),
        ({"foot": ()}, "line of the program at the foot"),
    ],
)
@BOTH
def test_missing_part(invoice: MadeInvoice, changes: dict[str, Any], part: str) -> None:
    message = f"The document has no {part}, although the layout always has them."

    answer = read_complete(vary(invoice, **changes))

    assert find_messages(answer, "part_missing") == message


@BOTH
def test_part_that_can_be_missing(invoice: MadeInvoice) -> None:
    """Not every issuer has each contact, and not every buyer has a number or a tax number."""
    without = {"buyer_tax": "", "buyer_names": ("Maple",), "seller_contacts": (), "note": ()}

    assert not list_warnings(vary(invoice, **without))


@pytest.mark.parametrize("place", range(5))
@BOTH
def test_contacts(invoice: MadeInvoice, place: int) -> None:
    """Each of them can be missing, and can be the only one, also without a tax number above it."""
    names = ("seller_phone", "bank_account", "iban", "seller_email", "seller_website")
    without = read_fields(with_contact(invoice, place))
    contact = invoice.seller_contacts[place]
    changed = vary(invoice, seller_tax="", seller_contacts=(contact,))
    alone = read_fields(changed)

    assert [name for name in names if name not in without] == [names[place]]
    assert [name for name in names if name in alone] == [names[place]]
    assert list_warnings(changed) == ["part_missing"]


@BOTH
def test_broken_web_address(invoice: MadeInvoice) -> None:
    """A long one is broken inside a word, so its lines belong together without a space."""
    lines = ("E-mail:", "the.workshop.for.paper.kites.and.lanterns.of.every.length@kites.exam", "ple.com")
    fields = read_fields(with_contact(invoice, 3, *lines))

    assert fields["seller_email"] == f"{lines[1]}{lines[2]}"
    assert fields["seller_website"] == "kites.example.com"


@pytest.mark.parametrize("line", ["Paid", "88", "Fax: 23", "Phone number: +00 555 0182"])
@BOTH
def test_text_below_contacts(invoice: MadeInvoice, line: str) -> None:
    website = invoice.seller_contacts[-1]

    assert line in list_leftovers(with_contact(invoice, 4, website, line))


@pytest.mark.parametrize("rest", ["+00 555 0181 Paid", "kites@example.com", "Paid", "+00 555 0181 Fax: 23"])
@BOTH
def test_unusual_phone(invoice: MadeInvoice, rest: str) -> None:
    label = invoice.seller_contacts[0].split(":")[0]
    leftovers = list_leftovers(with_contact(invoice, 0, f"{label}: {rest}"))

    assert any(rest in text for text in leftovers)


def test_exchanged_labels() -> None:
    """The form of a value contradicts its label."""
    lines = ["E-mail: kites.example.com", "Web: kites@example.com"]
    changed = with_contact(with_contact(PLAIN, 4), 3, *lines)

    assert list_leftovers(changed) == lines


def test_exchanged_parties() -> None:
    leftovers = list_leftovers(vary(party_labels=("Customer:", "Supplier:")))

    assert {"Customer:", "Supplier:", "Paper Kite Test Ltd."} <= set(leftovers)


@pytest.mark.parametrize("number", ["EX 123 456 789", "XX00000313"])
def test_unusual_tax_number(number: str) -> None:
    known = read_complete(vary(buyer_tax=f"Tax number: {number}"))
    line = f"Fiscal code: {number}"

    assert known.data.model_dump()["buyer_tax_number"] == number
    assert number in find_messages(known, "unusual_number")
    assert list_leftovers(vary(FOREIGN, buyer_tax=line)) == [line]


@pytest.mark.parametrize(
    "line",
    ["Tax number: 00000313-0-00 Paid", "Tax number: 00000313-0-007", "Tax number: Paid", "Phone: 555 77", "Paid"],
)
def test_line_that_is_no_tax_number(line: str) -> None:
    assert line in list_leftovers(vary(buyer_tax=line))
