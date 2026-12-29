"""Tests of the parts of Invoice / alza that a document can have or lack."""

import time

import pytest
from alza import (
    CREDIT,
    PLAIN,
    change_pair,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
)
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, Complete, parse_pdf, serialize_result
from made_alza import DATES, MadeInvoice, MadeRow, make_invoice
from made_pdfs import draw_text

DATA = read_fields(PLAIN)
NOTES = (*PLAIN.note, "Every plank has a grain of its own, so no two of them look the same.")
NOTHING_BELOW = vary(
    payment_note="",
    erasure_codes=(),
    identifiers=(),
    note=(),
    offers=(),
    advertisement=(),
    terms=(),
)


def find_changes(invoice: MadeInvoice) -> dict[str, object]:
    """Returns the fields that are not as in the plain document. A field that is missing is nothing."""
    fields = read_fields(invoice)
    names = DATA.keys() | fields.keys()
    changes = {}
    for name in names:
        if fields.get(name) != DATA.get(name):
            changes[name] = fields.get(name)
    return changes


def list_texts(invoice: MadeInvoice) -> dict[str, str]:
    return {text.name: text.text for text in read_complete(invoice).variable_texts}


def test_everything_is_read() -> None:
    expected = {
        "invoice_number": "KTE-2032-58",
        "issue_date": "2032-10-06",
        "supply_date": "2032-10-02",
        "due_date": "2032-10-21",
        "received_date": "2032-10-14",
        "seller_address": "31 Invented Way, Third Floor on the Left, 00058 Kite Hill",
        "seller_phone": "+580000000058",
        "erasure_codes": [{"product": "For KT58", "code": "SAMPLE-ERASE-58"}],
    }

    assert expected.items() <= DATA.items()
    assert list_warnings(PLAIN) == []


@pytest.mark.parametrize(
    ("changes", "missing"),
    [
        ({"offers": ()}, {"offers": []}),
        ({"note": ()}, {"note": None}),
        ({"note": (), "offers": ()}, {"note": None, "offers": []}),
        ({"erasure_codes": ()}, {"erasure_codes": []}),
        ({"identifiers": ()}, {"product_identifiers": None}),
        ({"erasure_codes": (), "identifiers": ()}, {"erasure_codes": [], "product_identifiers": None}),
        ({"payment_note": ""}, {"payment_note": None}),
        ({"advertisement": ()}, {}),
        ({"offers_note": ""}, {}),
        ({"terms": ()}, {}),
        ({"mark": ""}, {"security_mark": None}),
        ({"program": ""}, {}),
        ({"has_page_count": False}, {}),
        ({"buyer_vat": ""}, {"buyer_vat_number": None}),
        ({"buyer_registration": ""}, {"buyer_registration_number": None}),
        ({"email": "", "phone": ""}, {"buyer_email": None, "buyer_phone": None}),
        ({"dates": change_pair(DATES, "received", "")}, {"received_date": None}),
        ({"moved": ""}, {}),
        ({"moved": "advertisement"}, {}),
        ({"moved": "offers"}, {}),
        ({"note": NOTES}, {"note": "\n".join(NOTES)}),
    ],
)
def test_optional_part_changes_only_its_own_field(changes: dict[str, object], missing: dict[str, object]) -> None:
    invoice = vary(**changes)

    assert find_changes(invoice) == missing
    assert list_warnings(invoice) == []


def test_document_can_end_with_the_totals() -> None:
    texts = list_texts(NOTHING_BELOW)

    assert texts.keys() == {"page_numbers", "boxed_letter", "printed_by"}


def test_document_without_rows_has_a_total() -> None:
    nothing = "0,00 HUF"

    invoice = vary(rows=(), gross_total=nothing, total=nothing, rates=())
    fields = read_fields(invoice)

    assert fields["items"] == []
    assert fields["total"] == "0.00"


def test_credit_note_names_the_original_invoice() -> None:
    fields = read_fields(CREDIT)

    expected = {
        "kind": "credit note",
        "original_invoice_number": "KTE-2032-31",
        "original_invoice_date": "2032-09-17",
        "total": "-3600.00",
        "vat_rates": [{"rate": "20", "net": "3000.00", "vat": "600.00"}],
        "vat_rates_without_sign": True,
    }

    assert expected.items() <= fields.items()
    assert list_warnings(CREDIT) == []


def test_offers_of_one_product_all_name_it() -> None:
    offers = (("Paper kite:",), ("- new tail", "1450,00", "2032.11.20"), ("- new string", "450,00", "2032.11.21"))

    first, second = read_fields(vary(offers=offers))["offers"]

    assert first["product"] == "Paper kite"
    assert second == {
        "product": "Paper kite",
        "name": "new string",
        "price": "450.00",
        "available_until": "2032-11-21",
    }


@pytest.mark.parametrize(
    "offers",
    [
        (("Paper kite:",), ("- new tail", "1450,00", "20.11.2032")),
        (("Paper kite:",), ("- new tail", "1450", "2032.11.20")),
        (("Paper kite:",), ("new tail", "1450,00", "2032.11.20")),
        (("Paper kite:",),),
    ],
)
def test_offer_of_another_form_is_left_over(offers: tuple[tuple[str, ...], ...]) -> None:
    assert PLAIN.offers_title in list_leftovers(vary(offers=offers))


def test_empty_line_in_the_terms_is_no_end() -> None:
    texts = list_texts(vary(terms=("A first line.", "", "A second one.")))

    assert texts["terms"] == "A first line.\nA second one."


@pytest.mark.parametrize(
    "line",
    [
        "Payment due: 2032.10.30",
        "Total: 17",
    ],
)
def test_label_in_the_terms_leaves_them(line: str) -> None:
    assert line in list_leftovers(vary(terms=("A first line.", line)))


@pytest.mark.parametrize(
    "operator",
    [b"1 1 1 rg", b"3 Tr"],
    ids=[
        "white",
        "invisible",
    ],
)
def test_hidden_text_is_reported_and_never_read(operator: bytes) -> None:
    # In the originals, the number of pages and a number of the version are hidden.
    texts = draw_text(290, 824, "total: 9") + draw_text(400, 60, "Version 7")

    drawing = b"q %b %b Q " % (operator, texts)

    answer = read_complete(vary(drawing=drawing, has_page_count=False))

    assert answer.data == read_complete(PLAIN).data
    assert {warning.code for warning in answer.warnings} == {"invisible_text"}


def test_bars_neither_disturbs_nor_slows_down() -> None:
    bars = [b"%g 740 1 30 re f " % left for left in range(50, 430, 2)]
    invoice = vary(drawing=b"".join(bars))
    start = time.monotonic()
    read_complete(PLAIN)
    plain = time.monotonic() - start

    assert not find_changes(invoice)
    assert time.monotonic() - start < 4 * plain + 1


def test_missing_total_makes_the_document_incomplete() -> None:
    assert "Rounding:" in list_leftovers(vary(total="Paid HUF"))


def test_page_number_that_does_not_fit_is_left_over() -> None:
    leftovers = list_leftovers(vary(words={"page_count": "total: 1"}))

    assert set(leftovers) == {"total: 1 2"}


@pytest.mark.parametrize(
    "changes",
    [
        {"payment_note": "CANCELLED"},
        {"note": ("VOID",)},
        {"note": (*PLAIN.note, "UNPAID")},
        {"offers_title": "CANCELLED"},
        {"offers_note": "VOID"},
        {"terms": ("CANCELLED",)},
    ],
)
def test_unknown_sentence_is_returned_with_a_warning(changes: dict[str, object]) -> None:
    answer = read_complete(vary(**changes))

    warning = only(answer.warnings)
    assert warning.code == "unknown_message"
    assert str(warning.text) in serialize_result(answer)


def test_all_unknown_sentences_share_one_warning() -> None:
    answer = read_complete(vary(note=("VOID",), offers_note="UNPAID"))

    message = only(answer.warnings).message
    assert '"VOID", "UNPAID"' in message


def test_title_without_an_advertisement_is_left_over() -> None:
    assert "CANCELLED" in list_leftovers(vary(advertisement=("CANCELLED",)))


NO_PRICE = ("1", "0,00", "0,00", "0,00", "20", "0,00", "")
FREE = MadeRow(code=("FREE",), numbers=NO_PRICE)


@pytest.mark.parametrize(
    ("moved", "rows", "is_complete"),
    [
        ("identifiers", 22, True),
        ("note", 18, True),
        ("identifiers", 3, False),
        ("note", 3, False),
    ],
)
def test_part_moves_only_if_it_has_no_space(moved: str, rows: int, *, is_complete: bool) -> None:
    free = tuple(FREE for _ in range(rows))
    invoice = vary(rows=PLAIN.rows + free, moved=moved)

    answer = parse_pdf(make_invoice(invoice), SHIPPED_LIBRARY)

    assert isinstance(answer, Complete) is is_complete


@pytest.mark.parametrize("terms", [PLAIN.terms, ()])
def test_missing_terms_can_be_a_lost_page(terms: tuple[str, ...]) -> None:
    expected = [] if terms else ["last_page_unknown"]

    assert list_warnings(vary(terms=terms, has_page_count=False)) == expected
