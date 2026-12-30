"""Tests of Invoice / Innvoice: the two boxes, the notes and texts at places where none belongs."""

import re
from typing import TYPE_CHECKING

import pytest
from checks import list_words
from deterministic_parser import SHIPPED_LIBRARY, Incomplete, parse_pdf
from deterministic_parser.schemas.invoice.innvoice.v0001.labels import CLEAR_LABELS
from innvoice import (
    BOTH,
    FOREIGN,
    PLAIN,
    PROFORMA,
    change,
    find_messages,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_last_item,
    with_note,
    with_stray,
)
from made_innvoice import BUYER, INDENTED, LEFT, NOTES, MadeInvoice, make_invoice

if TYPE_CHECKING:
    from deterministic_parser.schema import Label

# It fills its line, so it can go on on the next one.
LONG_MEANING = f"Margin scheme{' Margin scheme' * 8}"
STAMPS = ("CANCELLED", "This invoice is void", "Invoice cancelled", "UNPAID")


@BOTH
def test_long_names(invoice: MadeInvoice) -> None:
    fields = read_fields(vary(invoice, buyer_names=("Sam Placeholder and the", "Society of Lanterns")))

    assert fields["buyer_name"] == "Sam Placeholder and the\nSociety of Lanterns"
    assert fields["buyer_address"] == "Pretend Town\n31 Pretend Road\n00313"


@BOTH
def test_empty_boxes(invoice: MadeInvoice) -> None:
    without_seller = vary(invoice, seller_names=(), seller_address=(), seller_details=())
    empty = vary(without_seller, buyer_names=(), buyer_address=(), buyer_details=())
    fields = "\n".join(read_fields(empty))

    assert not re.findall(r"\b(?:seller|buyer|bank)", fields)


@BOTH
def test_buyer_without_tax_number(invoice: MadeInvoice) -> None:
    fields = read_fields(vary(invoice, buyer_details=()))

    assert "buyer_tax_number" not in fields
    assert fields["seller_tax_number"] == "00000081-0-00"


def test_exchanged_tax_labels() -> None:
    """The form of a number contradicts its label."""
    details = ("Tax number: XX00000081", "EU tax number: 00000081-0-00")

    assert set(list_leftovers(vary(seller_details=details))) == set(details)


@pytest.mark.parametrize("number", ["00000313-0-007", "00000313-0-00 88", "EX 123 456 789"])
def test_unusual_tax_number(number: str) -> None:
    known = read_complete(vary(buyer_details=(f"Tax number: {number}",)))

    assert known.data.model_dump()["buyer_tax_number"] == number
    assert number in find_messages(known, "unusual_number")
    line = f"Fiscal code: {number}"
    assert list_leftovers(vary(FOREIGN, buyer_details=(line,))) == [line]


@pytest.mark.parametrize(
    "line",
    ["Tax number: 00000313-0-00 Paid", "Phone: 555 77", "Phone 55577", "Tax number: Paid"],
)
def test_line_that_is_no_field(line: str) -> None:
    assert list_leftovers(vary(buyer_details=(line,))) == [line]


@BOTH
def test_labels_in_address(invoice: MadeInvoice) -> None:
    """A label of the layout stops the address, and one of another kind causes a warning."""
    known = vary(invoice, buyer_address=change(invoice.buyer_address, {1: "Payment due: 2031.06.01."}))
    other = vary(invoice, buyer_address=change(invoice.buyer_address, {1: "Fax: 23"}))

    assert list_leftovers(known) == ["Pretend Town", "Payment due: 2031.06.01.", "00313"]
    assert list_warnings(other) == ["labelled_line_in_text"]


@pytest.mark.parametrize("line", ["Phone 12 345 678", "Tax number EX 123 456 789", "900 000 39 Town", "Ref 123456789"])
@BOTH
def test_number_in_address(invoice: MadeInvoice, line: str) -> None:
    """A number that is too long for an address may be a value whose label has no colon."""
    first, *others = invoice.buyer_address
    for changed in (
        vary(invoice, buyer_names=(*invoice.buyer_names, line)),
        vary(invoice, buyer_address=(first, line, *others)),
        vary(invoice, buyer_address=(first, *others, line)),
    ):
        answer = parse_pdf(make_invoice(changed), SHIPPED_LIBRARY)
        assert line in find_messages(answer, "unusual_number") or isinstance(answer, Incomplete)


def test_sentences_of_program() -> None:
    fields = read_fields(PLAIN)

    assert fields["notes"] == "\n".join(filter(None, PLAIN.notes))
    assert (fields["proforma_number"], fields["is_paid"]) == ("730000473", True)
    usual, without_vat = fields["vat_rates"]
    assert "name" not in usual
    assert without_vat["name"] == "Margin scheme"


def test_notes_without_sentences() -> None:
    fields = read_fields(vary(notes=("Handle the lantern with care.",)))

    assert not {"proforma_number", "is_paid"} & fields.keys()
    assert "notes" not in read_fields(vary(notes=()))


def test_contradictory_numbers_of_a_proforma() -> None:
    other = vary(PROFORMA, notes=("Proforma: 730000474",))
    several = vary(notes=("Proforma: 730000474", "Proforma: 730000475"))
    unusual = vary(notes=("Proforma: 2031.05.08",))

    assert list_warnings(other) == ["contradictory_number"]
    assert list_warnings(several) == ["contradictory_number"]
    assert "proforma_number" not in read_fields(several)
    assert "unusual_number" in list_warnings(unusual)


def test_meaning_that_can_go_on() -> None:
    """Nothing shows whether the line below a full one belongs to it, so the meaning stays in the notes only."""
    long = f"0% - MGN: {'Margin scheme ' * 9}".strip()

    fields = read_fields(vary(notes=(long, "and so on")))

    assert "name" not in fields["vat_rates"][1]


@pytest.mark.parametrize("other", ["Tax free", LONG_MEANING])
@BOTH
def test_contradictory_meanings(invoice: MadeInvoice, other: str) -> None:
    """Two meanings of the same code leave its name empty. It makes no difference whether one of them can go on."""
    first, *rest = invoice.notes
    second = f"0% - MGN: {other}"

    for notes in ((first, second, *rest), (second, first, *rest)):
        changed = vary(invoice, notes=notes)
        assert "name" not in read_fields(changed)["vat_rates"][1]
        assert "contradictory_name" in list_warnings(changed)


@BOTH
def test_repeated_meaning(invoice: MadeInvoice) -> None:
    repeated = with_note(invoice, invoice.notes[0])

    assert read_fields(repeated)["vat_rates"][1]["name"] == "Margin scheme"
    assert not list_warnings(repeated)


@pytest.mark.parametrize("stamp", STAMPS)
@BOTH
def test_stamps(invoice: MadeInvoice, stamp: str) -> None:
    """Wherever it is read as a free text, it comes back with a warning."""
    for changed in (
        with_note(invoice, stamp),
        with_last_item(invoice, notes=(stamp,)),
        with_last_item(invoice, names=("Lantern", stamp)),
        vary(invoice, buyer_names=(*invoice.buyer_names, stamp)),
        vary(invoice, buyer_address=(stamp, *invoice.buyer_address)),
        vary(invoice, program=stamp),
    ):
        assert stamp in find_messages(read_complete(changed), "unknown_message")


@pytest.mark.parametrize(
    "line", ["Payment due: 2031.06.01.", "Total: 5 Ft", "Payable 7 Ft", "Tax number: 7", "Payable"]
)
@BOTH
def test_label_in_notes(invoice: MadeInvoice, line: str) -> None:
    assert line in list_leftovers(with_note(invoice, line))


@pytest.mark.parametrize("label", CLEAR_LABELS)
@BOTH
def test_words_of_a_label_in_notes(invoice: MadeInvoice, label: Label) -> None:
    for words in list_words(label):
        line = f"Please see the {words} above."

        assert list_warnings(with_note(invoice, line)) == ["labelled_line_in_text"]


@BOTH
def test_unknown_label_in_notes(invoice: MadeInvoice) -> None:
    assert list_warnings(with_note(invoice, "Fax: 23")) == ["labelled_line_in_text"]


@pytest.mark.parametrize("text", ["7", "Paid"])
@pytest.mark.parametrize(
    ("left", "top"),
    [
        (LEFT, 100),
        (430, 100),
        (LEFT, 222),
        (BUYER, 210),
        (LEFT, 300),
        (180.3, 290.4),
        (INDENTED, 340),
        (LEFT, 440),
        (LEFT, 482.8),
        (LEFT, 540),
        (LEFT, 575.7),
        (NOTES, 610),
        (LEFT, 700),
        (300, 640),
        (LEFT, 830),
    ],
)
@BOTH
def test_stray_texts(invoice: MadeInvoice, left: float, top: float, text: str) -> None:
    assert list_leftovers(with_stray(invoice, left, top, text))
