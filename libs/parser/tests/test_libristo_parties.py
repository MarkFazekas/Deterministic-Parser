"""Checks the names, the addresses and the numbers of Invoice / Libristo, and the line above the table."""

from typing import TYPE_CHECKING

import pytest
from checks import list_words
from deterministic_parser.schemas.invoice.libristo.v0001.labels import SENTENCE_LABELS
from libristo import (
    BOTH,
    PLAIN,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Label
    from made_libristo import MadeSale

NAME_AND_ADDRESS = PLAIN.buyer[:-1]
LONG_NAME = ("Alexandra Placeholder of", "the Paper Lantern and", "the Tin Whistle")


@BOTH
def test_empty_company_number_takes_no_value(sale: MadeSale) -> None:
    label, _, tax_number = sale.buyer_numbers
    fields = read_fields(vary(sale, buyer_numbers=(label, tax_number)))

    assert "buyer_company_number" not in fields
    assert fields["buyer_tax_number"] == "YY00000313"


@BOTH
def test_both_numbers_empty(sale: MadeSale) -> None:
    label, _, tax_number = sale.buyer_numbers
    tax_label = tax_number.removesuffix(" YY00000313")
    fields = read_fields(vary(sale, buyer_numbers=(label, tax_label)))

    assert "buyer_company_number" not in fields
    assert "buyer_tax_number" not in fields


def test_value_below_an_empty_label_is_its() -> None:
    fields = read_fields(vary(buyer_numbers=("Company no.:", "Tax no.:", "YY00000313")))

    assert "buyer_company_number" not in fields
    assert fields["buyer_tax_number"] == "YY00000313"


def test_two_lines_below_a_label() -> None:
    left = list_leftovers(vary(buyer_numbers=(*PLAIN.buyer_numbers, "7")))

    assert left == ["YY00000313", "7"]


def test_exchanged_number_labels() -> None:
    exchanged = ("Tax no.:", "00-00-000313", "Company no.: 7")

    assert list_leftovers(vary(buyer_numbers=exchanged)) == list(exchanged)


@pytest.mark.parametrize("name", ["seller", "buyer", "delivery"])
@BOTH
def test_text_below_the_country(sale: MadeSale, name: str) -> None:
    lines = (*getattr(sale, name), "7")

    assert list_leftovers(vary(sale, **{name: lines})) == ["7"]


@pytest.mark.parametrize("form", ["KG", "AG", "SE"])
@pytest.mark.parametrize("name", ["seller", "buyer", "delivery"])
@BOTH
def test_legal_form_on_its_own_line(sale: MadeSale, name: str, form: str) -> None:
    label, *address = getattr(sale, name)
    start = ("Lantern Trading GmbH & Co.", form)
    lines = (*start, *address)
    company = vary(sale, recipient=(f"/ {start[0]}",))
    whole = {name: (label, *lines)}
    more = {name: (label, *start, "YY", "7")}
    fields = read_fields(vary(company, **whole))

    assert fields[name].splitlines() == list(lines)
    assert "7" in list_leftovers(vary(company, **more))


@pytest.mark.parametrize("name", ["seller", "buyer", "delivery"])
def test_address_without_a_country(name: str) -> None:
    lines = getattr(PLAIN, name)[:-1]

    assert list_warnings(vary(**{name: lines})) == ["part_missing"]


@pytest.mark.parametrize(
    ("line", "codes"),
    [
        ("Invoice cancelled", ["unknown_message"]),
        ("VAT ID: 900 000 39", ["labelled_line_in_text", "unusual_number"]),
        ("Phone 900 000 3900", ["unusual_number"]),
    ],
)
def test_other_line_in_an_address(line: str, codes: list[str]) -> None:
    sale = vary(buyer=(*NAME_AND_ADDRESS, line, "YY"))

    assert sorted(list_warnings(sale)) == codes
    assert line in read_fields(sale)["buyer"]


def test_label_in_an_address() -> None:
    sale = vary(buyer=(*NAME_AND_ADDRESS, "Tax no.: 7", "YY"))

    assert "Tax no.: 7" in list_leftovers(sale)


@BOTH
def test_long_names_and_addresses(sale: MadeSale) -> None:
    long = vary(
        sale,
        buyer=(sale.buyer[0], *LONG_NAME, "YY"),
        delivery=(sale.delivery[0], *LONG_NAME, "YY"),
        recipient=("/ Alexandra Placeholder of the Paper", "Lantern and the Tin Whistle"),
    )
    fields = read_fields(long)

    assert list_warnings(long) == []
    assert fields["buyer"].splitlines() == [*LONG_NAME, "YY"]
    assert fields["delivery"] == fields["buyer"]
    assert fields["recipient"] == "Alexandra Placeholder of the Paper\nLantern and the Tin Whistle"


@pytest.mark.parametrize("name", ["Alex Placeholder", "Sam", "Sam Placeholder 7"])
def test_other_recipient(name: str) -> None:
    assert list_warnings(vary(recipient=(f"/ {name}",))) == ["contradictory_name"]


def test_no_packing_code() -> None:
    fields = read_fields(vary(goods="__:4"))

    assert fields["goods_count"] == "4"
    assert "packing_code" not in fields


@pytest.mark.parametrize("carrier", ["BOAT-3 / 4100 482", "BOAT-3 / 4100481 7", "BOAT-3"])
def test_other_order_number_at_the_carrier(carrier: str) -> None:
    assert carrier in list_leftovers(vary(carrier=carrier))


@BOTH
def test_state_in_a_long_note(sale: MadeSale) -> None:
    note = "This invoice has been cancelled by the shop on the day before"

    assert list_warnings(vary(sale, note=(note,))) == ["unknown_message"]


@pytest.mark.parametrize("label", SENTENCE_LABELS)
def test_words_of_a_label_in_a_note(label: Label) -> None:
    for words in list_words(label):
        changed = vary(note=(f"See the {words}.",))

        assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize(
    "line", ["Our tax no.: 7", "Our order number: 7", "Amount to pay 7000", "See the amount to pay"]
)
def test_label_with_its_value_in_a_note(line: str) -> None:
    assert line in list_leftovers(vary(note=(line,)))


@pytest.mark.parametrize("text", ["CANCELLED", "This invoice is void."])
@pytest.mark.parametrize("name", ["note", "advertisement"])
def test_message_about_the_state(name: str, text: str) -> None:
    assert "unknown_message" in list_warnings(vary(**{name: (text,)}))


@pytest.mark.parametrize("contact", ["lamp@example.org | +00 555 0481", "", "lamp@example.org | www.example.org"])
def test_part_of_the_contact_missing(contact: str) -> None:
    assert list_warnings(vary(contact=contact)) == ["part_missing"]


@pytest.mark.parametrize("part", ["www.example.org7", "Paid", "lamp@example.org"])
def test_other_contact(part: str) -> None:
    contact = f"lamp@example.org | +00 555 0481 | {part}"

    assert list_leftovers(vary(contact=contact)) == [part]
