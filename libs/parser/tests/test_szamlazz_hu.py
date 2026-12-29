"""Tests of Invoice / szamlazz-hu: optional parts, both designs and pages. The samples are in `cases`."""

from typing import Any

import pytest
from made_szamlazz_hu import CODE_ROW, PAGE_BREAK, MadeRow
from szamlazz_hu import LANTERN, PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary

NOTED = MadeRow(note=("Red", "Made of paper"))
TWO_PAGES = (LANTERN, PAGE_BREAK, CODE_ROW)
METHOD, _, SUPPLY, ISSUE = PLAIN.details
LONG_COMMENT = tuple(f"This is line {number} of a long comment." for number in range(1, 41))


def test_every_field_is_read() -> None:
    fields = read_fields(PLAIN)

    assert fields.pop("items") == [
        {
            "name": "Paper lantern",
            "quantity": "2",
            "unit": "pcs",
            "unit_price": "1370",
            "net": "2740",
            "vat_rate": "20",
            "vat": "548",
            "gross": "3288",
        },
        {
            "name": "Handling",
            "quantity": "1",
            "unit": "pcs",
            "unit_price": "430",
            "net": "430",
            "vat_code": "TRL",
            "vat": "0",
            "gross": "430",
        },
    ]
    assert fields == {
        "title": "INVOICE",
        "kind": "invoice",
        "invoice_number": "LAN-2031-31",
        "supply_date": "2031-02-03",
        "issue_date": "2031-02-04",
        "due_date": "2031-02-18",
        "payment_method": "bank transfer",
        "order_number": "LA-7031",
        "signature_note": "The invoice is valid without signature and stamp!",
        "seller": "Lanterns Test Ltd\n31 Invented Way",
        "seller_tax_number": "30000031-3-31",
        "seller_phone": "+31000000031",
        "seller_mailing_address": "31 Sample City",
        "bank_name": "Made-up Bank",
        "bank_account": "30000031-31000003-00000031",
        "buyer": "Kim Placeholder\n9 Made-up Road",
        "buyer_tax_number": "90000039-3-39",
        "net_total": "3170",
        "vat_total": "548",
        "gross_total": "3718",
        "vat_rates": [{"rate": "20", "vat": "548"}, {"name": "Trellis relief", "vat": "0"}],
        "total": "3718",
        "currency": "HUF",
        "currency_symbol": "Ft",
    }
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize(
    ("changes", "missing"),
    [
        ({"logo": ""}, set[str]()),
        ({"words": {"signature": ""}}, {"signature_note"}),
        ({"seller": ()}, {"seller", "seller_tax_number"}),
        ({"buyer": ()}, {"buyer", "buyer_tax_number"}),
        ({"bank": ()}, {"bank_name", "bank_account"}),
        ({"bank": PLAIN.bank[:1]}, {"bank_account"}),
        # The line of the name stays empty, or the account number moves up.
        ({"bank": ("", *PLAIN.bank[1:])}, {"bank_name"}),
        ({"bank": PLAIN.bank[1:]}, {"bank_name"}),
        ({"contacts": ()}, {"seller_phone", "seller_mailing_address"}),
        ({"contacts": PLAIN.contacts[:1]}, {"seller_phone"}),
        ({"contacts": PLAIN.contacts[1:]}, {"seller_mailing_address"}),
        ({"details": PLAIN.details[1:]}, {"payment_method"}),
        ({"details": (METHOD, SUPPLY, ISSUE)}, {"order_number"}),
        ({"details": ()}, {"payment_method", "order_number", "supply_date", "issue_date"}),
        ({"due": None}, {"due_date"}),
    ],
)
@pytest.mark.parametrize("has_brand", [False, True])
def test_optional_part_may_be_missing(changes: dict[str, Any], missing: set[str], *, has_brand: bool) -> None:
    changed = vary(has_brand=has_brand, **changes)
    names = read_fields(changed).keys()

    assert read_fields(PLAIN).keys() - names == missing
    assert not list_warnings(changed)


def test_note_of_the_service_may_be_missing() -> None:
    assert read_fields(vary(note="")) == read_fields(PLAIN)


def test_note_with_a_label_is_a_leftover() -> None:
    note = "Payment due: 2031.02.03."

    assert list_leftovers(vary(note=note)) == [note]


def test_older_design_has_the_note_at_the_right() -> None:
    texts = [text.text for text in read_complete(vary(has_brand=True)).variable_texts]

    assert f"LANTERN BILL\nLIGHT AND EASY\n{PLAIN.note}" in texts


@pytest.mark.parametrize("count", range(1, 7))
def test_seller_has_one_to_six_lines(count: int) -> None:
    lines = tuple(f"Line {number} of the seller" for number in range(count))
    fields = read_fields(vary(seller=lines))

    assert fields["seller"] == "\n".join(lines)


@pytest.mark.parametrize("top", [41, 95])
def test_lone_text_beside_the_seller_is_a_leftover(top: float) -> None:
    changed = vary(seller=(), extra=((1, 160.5, top, "Paid"),))

    assert "Paid" in list_leftovers(changed)


def test_first_number_columns_may_be_further_right() -> None:
    assert read_fields(vary(shift=5.6)) == read_fields(PLAIN)


def test_document_without_items_is_read() -> None:
    zero = ("0", "0", "0")
    changed = vary(rows=(), sums=zero, rates=(), total="0 Ft")
    fields = read_fields(changed)

    assert fields["total"] == "0"
    assert not fields["items"]


@pytest.mark.parametrize(
    "rows",
    [
        (NOTED, PAGE_BREAK, CODE_ROW),
        (LANTERN, PAGE_BREAK, CODE_ROW),
        # Only the totals are on the next page.
        (LANTERN, CODE_ROW, PAGE_BREAK),
        (CODE_ROW, NOTED, PAGE_BREAK),
    ],
)
def test_table_goes_on_on_the_next_page(rows: tuple[MadeRow | str, ...]) -> None:
    changed = vary(rows=rows)

    assert len(read_fields(changed)["items"]) == 2
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "printed",
    ["{word} 1/2", "{word} {page}/3", "{page}/{count} x", "{word} {page}/{count} 7"],
)
def test_wrong_page_number_is_not_read(printed: str) -> None:
    list_leftovers(vary(rows=TWO_PAGES, page_number=printed))


def test_other_text_in_a_repeated_part_is_a_leftover() -> None:
    stray = (2, 262, 58, "Paid")
    leftovers = list_leftovers(vary(rows=TWO_PAGES, extra=(stray,)))

    assert any("Paid" in text for text in leftovers)


def test_text_above_a_repeated_header_is_a_leftover() -> None:
    stray = (2, 41.1, 190, "Paid")
    changed = vary(rows=TWO_PAGES, extra=(stray,))

    assert "Paid" in list_leftovers(changed)


def test_other_sentence_below_the_table_is_a_leftover() -> None:
    changed = vary(rows=TWO_PAGES, words={"continued": "Paid"})

    assert list_leftovers(changed) == ["Paid"]


@pytest.mark.parametrize("comment", ["One.", "One./Two.", "One.//Two."])
@pytest.mark.parametrize("words", [{"signature": ""}, {}])
def test_comment_is_read(comment: str, words: dict[str, str]) -> None:
    lines = tuple(comment.split("/"))
    fields = read_fields(vary(comment=lines, words=words))

    assert fields["comment"] == "\n".join(filter(None, lines))


@pytest.mark.parametrize("shift", [-1.1, 0.5])
def test_comment_below_the_total_has_some_room(shift: float) -> None:
    changed = vary(comment=("One.",), words={"signature": ""}, comment_shift=shift)

    assert read_fields(changed)["comment"] == "One."


def test_comment_goes_on_on_the_next_page() -> None:
    answer = read_complete(vary(comment=LONG_COMMENT))

    assert "1/2\n2/2" in {text.text for text in answer.variable_texts}
    assert answer.data.model_dump()["comment"] == "\n".join(LONG_COMMENT)


def test_comment_does_not_go_on_after_a_page_with_room() -> None:
    leftovers = list_leftovers(vary(comment=LONG_COMMENT, room=60))

    assert leftovers[-1] == LONG_COMMENT[-1]


def test_text_far_below_the_total_is_a_leftover() -> None:
    changed = vary(extra=((1, 35.2, 690, "Paid"),))

    assert list_leftovers(changed) == ["Paid"]
