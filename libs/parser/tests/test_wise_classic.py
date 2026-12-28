"""Tests of the schema Invoice / Wise Classic with made-up invoices; the samples of the generator are in `cases`."""

from dataclasses import replace

import pytest
from made_classic_invoices import ClassicInvoice, ExtraText
from wise_classic import FOREIGN, PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

BANNER = "Send money abroad with Wise."


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == {
        "invoice_number": "A-17",
        "issue_date": "2026-12-27",
        "due_date": None,
        "currency": None,
        "total": "90.75",
        "currency_symbol": "$",
        "seller_name": "Sample Seller LLC",
        "seller_address": "1 Example Street\nSample City",
        "seller_contact": "555-0100\nseller@invoice.example",
        "buyer": "Sample Buyer Inc.\n2 Example Street",
        "items": [
            {
                "description": "Garden chair\nwith a red cover",
                "unit_cost": "40.00",
                "quantity": "2",
                "amount": "80.00",
            },
            {"description": "Cushion", "unit_cost": "12.50", "quantity": "1", "amount": "12.50"},
        ],
        "subtotal": "92.50",
        "discount": "-10.00",
        "tax_rate": "10",
        "tax": "8.25",
        "terms": "Payment is due within 15 days.",
        "bank_details": "Account holder: Sample Holder\nAccount number: 000",
    }


def test_only_the_symbol_causes_a_warning() -> None:
    assert [warning.code for warning in read_complete(PLAIN).warnings] == ["ambiguous_currency"]


@pytest.mark.parametrize(
    "changed",
    [
        replace(PLAIN, scale=0.6),
        replace(PLAIN, banner=BANNER),
        replace(PLAIN, table_left=200),
    ],
    ids=["scale", "banner", "wide table"],
)
def test_what_changes_no_data(changed: ClassicInvoice) -> None:
    assert read_fields(changed) == read_fields(PLAIN)


def test_empty_invoice() -> None:
    empty = ClassicInvoice(
        name=(),
        address=(),
        contacts=(),
        buyer=PLAIN.buyer[:1],
        number=PLAIN.number[:1],
        day=PLAIN.day[:1],
        items=(),
        rows=(("SUBTOTAL", "$0.00"), ("(TAX RATE)", "0%"), ("TAX", "$0.00")),
        total=("INVOICE TOTAL", "$0.00"),
        terms=(),
        bank=(),
    )
    fields = read_fields(empty)

    filled = [name for name, field in fields.items() if field]
    assert filled == ["total", "currency_symbol", "subtotal", "tax_rate", "tax"]
    assert fields["total"] == "0.00"


@pytest.mark.parametrize(
    ("printed", "expected"),
    [("03/04/2031", "2031-03-04"), ("2031-03-04", "2031-03-04"), ("04 Mar 2031", "2031-03-04")],
)
def test_date_formats(printed: str, expected: str) -> None:
    changed = replace(PLAIN, day=("DATE OF ISSUE", printed))

    assert read_fields(changed)["issue_date"] == expected


@pytest.mark.parametrize("printed", ["27/12/2031", "3/4/2031", "03.04.2031", "04 Abc 2031", "03/04/31"])
def test_unclear_date_is_a_leftover(printed: str) -> None:
    assert list_leftovers(replace(PLAIN, day=("DATE OF ISSUE", printed))) == [printed]


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ((300, 68, "Paid", 10), "Sample Seller LLC"),
        ((272, 72, "Paid", 10), "Sample Seller LLC"),
        ((170, 94, "Paid", 10), "1 Example Street"),
        ((400, 94, "Paid", 10), "555-0100"),
        ((170, 182.5, "Paid", 10), "Sample Buyer Inc."),
        ((120, 365, "Paid", 10), "A-17"),
        ((90, 363, "1", 10), "A-17"),
        ((140, 418, "Paid", 10), "12/27/2026"),
        ((330, 341, "Paid", 10), "Garden chair"),
        ((225, 503, "Paid", 10), "Payment is due within 15 days."),
        ((225, 547, "Paid", 10), "Account holder: Sample Holder"),
    ],
    ids=[
        "name",
        "small beside the name",
        "address",
        "contact",
        "buyer",
        "number",
        "raised letter",
        "date",
        "description",
        "terms",
        "bank details",
    ],
)
def test_text_beside_a_value_is_a_leftover(extra: ExtraText, expected: str) -> None:
    partial = read_incomplete(replace(PLAIN, extra=(extra,)))

    leftovers = " ".join(leftover.text for leftover in partial.leftovers)
    assert extra[2] in leftovers
    assert expected in leftovers
    assert expected not in str(partial.data)


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (100, 140),
        (252.7, 140),
        (70, 240),
        (70, 435),
        (252.7, 430),
        (520, 430),
        (70, 590),
        (70, 612),
        (70, 700),
        (480, 620),
    ],
)
def test_lone_text_is_a_leftover(left: float, top: float) -> None:
    extra = (left, top, "5.00", 10)
    partial = read_incomplete(replace(PLAIN, extra=(extra,)))

    assert [leftover.text for leftover in partial.leftovers] == ["5.00"]
    complete = read_complete(PLAIN)
    filled = complete.data.model_dump(mode="json", exclude_none=True)
    assert partial.model_dump(mode="json")["data"] == filled


@pytest.mark.parametrize(
    ("changed", "extra"),
    [
        (replace(PLAIN, address=()), (70, 120, "Copy", 10)),
        (replace(PLAIN, buyer=("BILLED TO",)), (70, 220, "Copy", 10)),
        (replace(PLAIN, number=("INVOICE NUMBER",)), (70, 380, "Copy", 10)),
        (replace(PLAIN, day=("DATE OF ISSUE",)), (70, 435, "Copy", 10)),
        (PLAIN, (493.5, 360, "3", 6)),
        (PLAIN, (90, 364, "1", 6)),
        (PLAIN, (70, 125, "DRAFT", 9)),
        (replace(PLAIN, banner=BANNER), (373.6, 700, BANNER, 8)),
    ],
    ids=["address", "buyer", "number", "date", "raised digit", "small digit", "small text", "banner elsewhere"],
)
def test_text_at_another_place_is_a_leftover(changed: ClassicInvoice, extra: ExtraText) -> None:
    _, _, text, _ = extra

    assert list_leftovers(replace(changed, extra=(extra,))) == [text]


def test_other_text_instead_of_the_banner() -> None:
    assert list_leftovers(replace(PLAIN, banner="Send money home with Wise.")) == ["Send money home with Wise."]


@pytest.mark.parametrize(
    ("changed", "label"),
    [
        (replace(PLAIN, title="Credit note"), "Credit note"),
        (replace(PLAIN, buyer=("SHIP TO", "Sample Buyer Inc.")), "SHIP TO"),
        (replace(PLAIN, number=("QUOTE NUMBER", "A-17")), "QUOTE NUMBER"),
        (replace(PLAIN, day=("DUE DATE", "12/27/2026")), "DUE DATE"),
    ],
    ids=["title", "buyer", "number", "date"],
)
def test_label_with_another_meaning_is_a_leftover(changed: ClassicInvoice, label: str) -> None:
    assert list_leftovers(changed)[0] == label


@pytest.mark.parametrize("number", [("INVOICE NUMBER", "A-17"), ("INVOICE NUMBER", "A-17", "B-18")])
def test_text_below_the_number_is_a_leftover(number: tuple[str, ...]) -> None:
    # One line below the number. The date stays at its place, while a longer number would move it.
    top = 351.7 + 13.2 * len(number)
    extra = (70, top, "PAID", 10)
    changed = replace(PLAIN, number=number, extra=(extra,))

    assert "PAID" in list_leftovers(changed)


def test_long_number_moves_the_date() -> None:
    fields = read_fields(replace(PLAIN, number=("INVOICE NUMBER", "A-17", "B-18", "C-19")))

    assert fields["invoice_number"] == "A-17\nB-18\nC-19"
    assert fields["issue_date"] == "2026-12-27"


def test_english_document_of_another_kind() -> None:
    changed = replace(
        PLAIN,
        title="Quote",
        buyer=("SHIP TO", *PLAIN.buyer[1:]),
        number=("ORDER NUMBER", "A-17"),
        day=("VALID UNTIL", "12/27/2026"),
    )

    assert {"Quote", "SHIP TO", "ORDER NUMBER", "VALID UNTIL"} <= set(list_leftovers(changed))


def test_swapped_labels_are_leftovers() -> None:
    changed = replace(PLAIN, number=("DATE OF ISSUE", "A-17"), day=("INVOICE NUMBER", "12/27/2026"))

    assert list_leftovers(changed) == ["DATE OF ISSUE", "A-17", "INVOICE NUMBER", "12/27/2026"]


def test_document_in_another_language() -> None:
    answer = read_complete(FOREIGN)

    assert answer.data == read_complete(PLAIN).data
    codes = [warning.code for warning in answer.warnings]
    assert codes.count("unknown_label") == 15


@pytest.mark.parametrize(
    "known",
    [
        replace(FOREIGN, header=PLAIN.header),
        replace(FOREIGN, rows=PLAIN.rows),
        replace(FOREIGN, terms=PLAIN.terms),
        replace(FOREIGN, bank=PLAIN.bank),
    ],
    ids=["table", "totals", "terms", "bank details"],
)
def test_one_known_label_tells_the_language(known: ClassicInvoice) -> None:
    leftovers = list_leftovers(known)

    assert {"Bill", "CUSTOMER", "REFERENCE", "ISSUED"} <= set(leftovers)


@pytest.mark.parametrize(
    ("changed", "leftovers"),
    [
        (replace(PLAIN, day=()), ["INVOICE NUMBER", "A-17"]),
        (replace(PLAIN, number=()), ["DATE OF ISSUE", "12/27/2026"]),
        (
            replace(PLAIN, buyer=(), address=(), contacts=()),
            ["Sample Seller LLC"],
        ),
    ],
    ids=["date", "number", "buyer"],
)
def test_missing_label(changed: ClassicInvoice, leftovers: list[str]) -> None:
    assert list_leftovers(changed) == leftovers


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (replace(PLAIN, header=((), ("DESCRIPTION", "", "", "AMOUNT"))), "The header of the table is missing"),
        (replace(PLAIN, title=""), "The header of the table is missing"),
        (replace(PLAIN, rows=()), "The totals are missing"),
        (replace(PLAIN, total=()), "The total is missing"),
    ],
    ids=["header", "title", "rows", "total"],
)
def test_missing_part(changed: ClassicInvoice, failure: str) -> None:
    assert read_incomplete(changed).failure == f"SchemaError: {failure}"
