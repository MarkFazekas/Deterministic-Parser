"""Tests of Invoice / Billsoft: its parts, present and absent, with known and with unknown labels."""

import pytest
from billsoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    find_messages,
    list_leftovers,
    list_warnings,
    pick,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
    with_cells,
)
from made_billsoft import MadeInvoice, MadeItem

NOTE = "The spout is new.\nThe lid is not."


@BOTH
def test_every_field(invoice: MadeInvoice) -> None:
    fields = read_fields(invoice)

    assert fields.pop("title") == invoice.title
    assert (fields.pop("kind", None) == "invoice") == (invoice is PLAIN)
    assert fields.pop("copy_note") == invoice.copy_note
    assert fields.pop("total_in_words") == invoice.words
    assert fields == {
        "invoice_number": "CK/2031-000017",
        "issue_date": "2031-05-08",
        "due_date": "2031-05-21",
        "currency": "HUF",
        "total": "4880",
        "currency_symbol": "Ft",
        "copy_count": 2,
        "seller_name": "Enamel Kettle Test Ltd.",
        "seller_address": "00081 Sample Town, 8 Invented Lane",
        "seller_tax_number": "00000081-0-00",
        "bank_account": "00000000-00000081-00000000",
        "bank_name": "Pretend Bank",
        "seller_email": "kettles@example.org",
        "buyer_name": "Sam Placeholder",
        "buyer_address": "00313 Pretend Town, 31 Pretend Road",
        "buyer_tax_number": "00000313-0-00",
        "payment_method": "Cash",
        "supply_date": "2031-05-06",
        "items": [
            {
                "name": "Enamel kettle",
                "classification": "00.73.11",
                "quantity": "3.00",
                "unit": "pcs",
                "discount_rate": "10",
                "unit_price": "1250.00",
                "net": "3375",
                "vat_rate": "20",
                "vat": "675",
                "gross": "4050",
            },
            {
                "name": "Old spout",
                "note": "It has a dent.",
                "quantity": "1.00",
                "unit": "job",
                "discount_rate": "0",
                "unit_price": "830.00",
                "net": "830",
                "vat_code": "MGN",
                "vat": "0",
                "gross": "830",
            },
        ],
        "vat_rates": [
            {"rate": "20", "net": "3375", "vat": "675", "gross": "4050"},
            {"code": "MGN", "name": "Margin scheme", "net": "830", "vat": "0", "gross": "830"},
        ],
        "net_total": "4205",
        "vat_total": "675",
        "gross_total": "4880",
    }


def test_known_labels_cause_no_warning() -> None:
    assert not read_complete(PLAIN).warnings


def test_unknown_labels_come_back() -> None:
    answer = read_complete(FOREIGN)
    messages = find_messages(answer, "unknown_label")

    for label in (*FOREIGN.terms, *FOREIGN.header, FOREIGN.seller, FOREIGN.buyer):
        assert f'"{label}"' in messages
    assert '"Left to settle:"' in messages
    # The three dates differ only by their order.
    assert find_messages(answer, "dates_by_order")
    # Every document has a line that certifies a copy and a total in words. A warning about them would tell nothing.
    assert not find_messages(answer, "unknown_message")


@pytest.mark.parametrize(("place", "label"), list(enumerate(PLAIN.terms)))
def test_one_known_label_is_not_enough(place: int, label: str) -> None:
    """A result that is part known and part guessed would hide which of the two each value is."""
    terms = change(FOREIGN.terms, {place: label})

    assert list_leftovers(vary(FOREIGN, terms=terms))


@pytest.mark.parametrize(("place", "label"), list(enumerate(FOREIGN.header)))
def test_unknown_label_in_known_document(place: int, label: str) -> None:
    header = change(PLAIN.header, {place: label})

    assert label in list_leftovers(vary(header=header))


def test_proforma() -> None:
    fields = read_fields(vary(title="Proforma", copies=("Copy 1, issued in 1 copy",)))

    assert pick(fields, "title", "kind", "copy_count") == ["Proforma", "proforma", 1]


def test_quantity_without_a_unit() -> None:
    fields = read_fields(with_cells(PLAIN, {0: "3.00"}))
    item = fields["items"][0]

    assert pick(item, "quantity", "unit") == ["3.00", None]


@BOTH
def test_unknown_title_has_no_kind(invoice: MadeInvoice) -> None:
    answer = read_complete(vary(invoice, title="Kettle paper"))
    fields = answer.data.model_dump()

    assert pick(fields, "title", "kind") == ["Kettle paper", None]
    assert find_messages(answer, "unknown_kind")


@BOTH
def test_longest_texts(invoice: MadeInvoice) -> None:
    first, last = invoice.items
    names = ("A kettle with a very long description that goes on at the", "next line")
    notes = tuple(NOTE.splitlines())
    changed = vary(
        invoice,
        seller_names=("Enamel Kettle Test", "Workshop Ltd."),
        buyer_address=("00313 Pretend Town", "31 Pretend Road"),
        items=(first, MadeItem(names, last.cells, notes)),
    )
    fields = read_fields(changed)

    assert fields["seller_name"] == "Enamel Kettle Test\nWorkshop Ltd."
    assert fields["buyer_address"] == "00313 Pretend Town\n31 Pretend Road"
    item = fields["items"][1]
    assert pick(item, "name", "note") == ["\n".join(names), NOTE]


@BOTH
def test_empty_document(invoice: MadeInvoice) -> None:
    empty = ("",) * len(invoice.term_cells)
    changed = vary(
        invoice,
        **dict.fromkeys(("seller_names", "seller_address", "buyer_names", "buyer_address", "buyer_details"), ()),
        seller_details=(),
        term_cells=empty,
        items=(),
        groups=(),
        total=(invoice.total[0], "0", "0", "0 Ft"),
        payable=invoice.payable.replace("4 880", "0"),
        number="",
        program="",
        program_note="",
    )
    if invoice is PLAIN:
        assert read_fields(changed)["total"] == "0"
    else:
        # Zeros agree in every order, so they do not tell which column is which.
        assert read_incomplete(changed).leftovers


def test_closing_note_with_number() -> None:
    note = "Based on proforma P-CK/2031-000009. This invoice needs no payment!"
    fields = read_fields(vary(closing=note))

    assert pick(fields, "closing_note", "other_document_number") == [note, "P-CK/2031-000009"]
    assert not list_warnings(vary(closing=note))


@BOTH
def test_unknown_sentence_comes_back_with_a_warning(invoice: MadeInvoice) -> None:
    note = "This one is worth nothing!"
    answer = read_complete(vary(invoice, closing=note))

    assert answer.data.model_dump()["closing_note"] == note
    assert note in find_messages(answer, "unknown_message")


@BOTH
def test_text_at_another_place_is_left_over(invoice: MadeInvoice) -> None:
    stamp = (1, 300, 600, "PAID", 7.85)

    assert "PAID" in list_leftovers(vary(invoice, extra=(stamp,)))


@BOTH
def test_other_number_at_the_bottom(invoice: MadeInvoice) -> None:
    assert "CK/2031-000018" in list_leftovers(vary(invoice, number="CK/2031-000018"))
