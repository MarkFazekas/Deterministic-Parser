"""Tests of Invoice / TenSoft: the names, the customer number and the addresses."""

from typing import TYPE_CHECKING

import pytest
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import UNIT
from tensoft import BOTH, list_leftovers, list_warnings, read_fields, vary

if TYPE_CHECKING:
    from made_tensoft import MadeInvoice

LONG_NAME = ("Sam Placeholder and the Very Old Society of Paper Lanterns and", "Kites of Pretend Town")
# There is no room behind it for a number in brackets.
FULL_LINE = "Sam Placeholder and the Very Old Society of Paper Lanterns of"


@pytest.mark.parametrize(
    ("line", "name", "number"),
    [
        ("Sam Placeholder  (313)", "Sam Placeholder", "313"),
        ("Maple (Holding)  (3140-07)", "Maple (Holding)", "3140-07"),
        ("Maple (Holding) Ltd.  (313)", "Maple (Holding) Ltd.", "313"),
        ("Maple (Holding)", "Maple (Holding)", None),
        ("Sam Placeholder", "Sam Placeholder", None),
    ],
)
@BOTH
def test_customer_number(invoice: MadeInvoice, line: str, name: str, number: str | None) -> None:
    changed = vary(invoice, buyer_names=(line,))
    fields = read_fields(changed)

    assert (fields["buyer_name"], fields.get("buyer_number")) == (name, number)
    assert not list_warnings(changed)


@BOTH
def test_doubtful_customer_number(invoice: MadeInvoice) -> None:
    """With only one space before them, brackets are a part of the name."""
    changed = vary(invoice, buyer_names=("Maple (2100)",))

    assert read_fields(changed)["buyer_name"] == "Maple (2100)"
    assert list_warnings(changed) == ["ambiguous_number"]


@pytest.mark.parametrize(
    ("line", "leftover"),
    [
        ("Maple  (Holding)", "(Holding)"),
        ("Maple  (313) Paid", "Maple (313) Paid"),
        ("Maple  (313)  (314)", "Maple (313) (314)"),
        ("Maple  (313 7)", "(313 7)"),
        ("Maple  (2031.05.08)", "(2031.05.08)"),
        ("(313)", "(313)"),
    ],
)
@BOTH
def test_brackets_that_are_left(invoice: MadeInvoice, line: str, leftover: str) -> None:
    assert list_leftovers(vary(invoice, buyer_names=(line,))) == [leftover]


@BOTH
def test_long_names(invoice: MadeInvoice) -> None:
    """The address stands directly below a long name, which leaves no empty line."""
    first, second = LONG_NAME
    buyer_names = (first, f"{second}  (313)")
    fields = read_fields(vary(invoice, seller_names=LONG_NAME, buyer_names=buyer_names))

    assert fields["seller_name"] == fields["buyer_name"] == "\n".join(LONG_NAME)
    assert fields["buyer_number"] == "313"
    assert fields["seller_address"] == "00081 Sample Town\n8 Invented Lane"
    assert fields["buyer_tax_number"] == "00000313-0-00"


@BOTH
def test_number_on_its_own_line(invoice: MadeInvoice) -> None:
    """A line break hides whether one or two spaces stand before the brackets, so there is a warning."""
    changed = vary(invoice, buyer_names=(FULL_LINE, "(313-000000-000000)"))
    fields = read_fields(changed)

    assert fields["buyer_name"] == FULL_LINE
    assert fields["buyer_number"] == "313-000000-000000"
    assert list_warnings(changed) == ["ambiguous_number"]


@pytest.mark.parametrize("line", ["(Holding-of-Lanterns)", "(2031.05.08)"])
@BOTH
def test_other_brackets_on_their_own_line(invoice: MadeInvoice, line: str) -> None:
    assert list_leftovers(vary(invoice, buyer_names=(FULL_LINE, line))) == [line]


@BOTH
def test_number_inside_the_second_line(invoice: MadeInvoice) -> None:
    """Only a number in brackets that is the whole line can be that of the customer."""
    fields = read_fields(vary(invoice, buyer_names=(FULL_LINE, "(313) and Kites")))

    assert fields["buyer_name"] == f"{FULL_LINE}\n(313) and Kites"
    assert "buyer_number" not in fields


@BOTH
def test_number_below_a_line_with_room(invoice: MadeInvoice) -> None:
    """The program would print it behind the name, so it is something else."""
    assert "(313)" in list_leftovers(vary(invoice, buyer_names=("Sam Placeholder", "(313)")))


@BOTH
def test_name_without_a_certain_end(invoice: MadeInvoice) -> None:
    """The last line of the name is full too, so the address can be a part of it."""
    names = (LONG_NAME[0], LONG_NAME[0])

    leftovers = list_leftovers(vary(invoice, seller_names=names))
    assert set(names) <= set(leftovers)


@pytest.mark.parametrize("line", ["Paid", "Deposit", "88"])
@BOTH
def test_text_below_short_name(invoice: MadeInvoice, line: str) -> None:
    names = ("Paper Kite Test Ltd.", line)

    leftovers = list_leftovers(vary(invoice, seller_names=names))
    assert set(names) <= set(leftovers)


@BOTH
def test_long_address(invoice: MadeInvoice) -> None:
    address = ("00081 Sample Town", "8 Invented Lane", "Second yard", "Sample County")
    fields = read_fields(vary(invoice, seller_address=address, buyer_address=("00313 Pretend Town",)))

    assert fields["seller_address"] == "\n".join(address)
    assert fields["buyer_address"] == "00313 Pretend Town"
    assert fields["seller_website"] == "kites.example.com"


@BOTH
def test_address_without_city(invoice: MadeInvoice) -> None:
    changed = vary(invoice, buyer_address=("", "8 Invented Lane"))

    assert read_fields(changed)["buyer_address"] == "8 Invented Lane"
    assert list_leftovers(vary(invoice, buyer_address=("00313 Pretend Town", "", "Paid"))) == [
        "00313 Pretend Town",
        "Paid",
    ]


def test_labels_in_address() -> None:
    """A label of another kind causes a warning, and one of the layout makes the block a leftover."""
    other = vary(buyer_address=("00313 Pretend Town", "31 Pretend Road", "Fax: 23"), buyer_tax="")
    known = vary(buyer_address=("00313 Pretend Town", "Invoice due 2031.05.09"))

    assert list_warnings(other) == ["labelled_line_in_text"]
    assert "Invoice due 2031.05.09" in list_leftovers(known)
    assert "Tax number 5512" in list_leftovers(vary(buyer_address=("00313 Pretend Town", "Tax number 5512")))


@BOTH
def test_third_line_of_address_with_label(invoice: MadeInvoice) -> None:
    """Without an empty line above it, it belongs to the address."""
    address = ("00313 Pretend Town", "31 Pretend Road", "Second yard")
    changed = vary(invoice, buyer_address=address, buyer_tax="Fax: 23")

    assert read_fields(changed)["buyer_address"].splitlines() == [*address, "Fax: 23"]
    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("line", ["Fiscal 123 456 789", "900 000 39 Pretend Town", "XX 1234567"])
@BOTH
def test_long_number_in_address(invoice: MadeInvoice, line: str) -> None:
    assert list_warnings(vary(invoice, buyer_address=(line, "31 Pretend Road"))) == ["unusual_number"]


@pytest.mark.parametrize("wording", UNIT.wordings)
@pytest.mark.parametrize("line", ["{} 5", "{} 5B, Dock Road", "{} 12 Dock Road"])
@BOTH
def test_address_with_the_word_of_a_label(invoice: MadeInvoice, line: str, wording: str) -> None:
    """Without a colon and with a short number, it is the number of a flat, in any language."""
    address = ("00313 Pretend Town", line.format(wording))
    changed = vary(invoice, seller_address=address, buyer_address=address)

    fields = read_fields(changed)
    assert fields["seller_address"] == fields["buyer_address"] == "\n".join(address)
    assert list_warnings(changed) == ["labelled_line_in_text", "labelled_line_in_text"]


@pytest.mark.parametrize("wording", UNIT.wordings)
@pytest.mark.parametrize("printed", [": 5", " 61.43", " 6,143", " 61 Ft", " 2031.05.08", ""])
def test_label_with_its_value_in_an_address(wording: str, printed: str) -> None:
    line = f"{wording}{printed}"

    assert line in list_leftovers(vary(buyer_address=("00313 Pretend Town", line)))
