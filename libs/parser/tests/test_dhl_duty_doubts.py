"""Tests of Invoice / DHL Duty: texts at other places, in other forms or with another meaning."""

from dataclasses import replace

import pytest
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import AMOUNT, QUANTITY
from dhl_duty import BOTH, FOREIGN, PLAIN, is_noticed, list_leftovers, list_warnings, read_fields, reshape
from made_dhl_duty import Drawn, MadeInvoice

STATUS = "unknown_message"
UNUSUAL = "unusual_number"
# The values with a form of their own.
CODES = ("partner", "number", "waybill", "date", "due", "sender", "receiver", "declaration", "supply", "website")
# Those that nothing can touch without a leftover.
CHECKED = ("number", "waybill", "date", "due", "sender", "declaration", "supply")
AMOUNTS = (
    *("net_total", "vat_total", "gross_total", "breakdown_vat"),
    *("duty", "import_vat", "public_total", "own", "payable", "total"),
)


@BOTH
@pytest.mark.parametrize("name", CODES)
@pytest.mark.parametrize("behind", ["{} Paid", "{} 88", "{} Fax: 23", "{} Due date"])
def test_text_behind_a_value(invoice: MadeInvoice, name: str, behind: str) -> None:
    assert list_leftovers(reshape(invoice, name, behind))


@BOTH
@pytest.mark.parametrize("name", CHECKED)
@pytest.mark.parametrize("form", ["7{}", "{}7", "{}PAID"])
def test_text_that_touches_a_value(invoice: MadeInvoice, name: str, form: str) -> None:
    assert list_leftovers(reshape(invoice, name, form))


@pytest.mark.parametrize("name", ["seller_tax_number", "buyer_tax_number", "partner"])
def test_unusual_number(name: str) -> None:
    assert list_warnings(reshape(PLAIN, name, "{}7")) == [UNUSUAL]


@BOTH
@pytest.mark.parametrize("name", ["number", "waybill", "declaration", "partner"])
@pytest.mark.parametrize("text", ["09/02/2031", "Paid", "1,830.00"])
def test_other_text_as_a_number(invoice: MadeInvoice, name: str, text: str) -> None:
    assert text in list_leftovers(invoice.write(**{name: text}))


@pytest.mark.parametrize("text", ["31/02/2031", "02/23/2031", "2031-02-23", "23.02.2031", "9/2/2031"])
def test_date_in_another_form(text: str) -> None:
    assert list_leftovers(PLAIN.write(due=text)) == [text]


@BOTH
def test_due_date_before_the_issue_date(invoice: MadeInvoice) -> None:
    exchanged = invoice.write(date="23/02/2031", due="09/02/2031")

    assert list_warnings(exchanged) == ["dates_doubtful"]


@pytest.mark.parametrize("text", ["Amount payable: Paid", "Amount payable:", "Amount payable: XQQ"])
def test_no_currency(text: str) -> None:
    changed = PLAIN.write(currency=text)

    assert is_noticed(changed)


@BOTH
@pytest.mark.parametrize("name", ["buyer_name", "buyer_street", "buyer_town", "consignee_name", "consignee_town"])
@pytest.mark.parametrize("text", ["Another line", ""])
def test_consignee_that_differs(invoice: MadeInvoice, name: str, text: str) -> None:
    assert is_noticed(invoice.write(**{name: text}))


@pytest.mark.parametrize("name", ["seller", "seller_address", "remark", "second_remark", "note"])
@pytest.mark.parametrize("text", ["Cancelled", "This invoice is void", "PAID"])
def test_word_about_the_state(name: str, text: str) -> None:
    assert list_warnings(PLAIN.write(**{name: text})) == [STATUS]


@pytest.mark.parametrize("text", ["Cancelled", "Credit note", "Already paid"])
def test_word_about_the_state_as_the_way_of_payment(text: str) -> None:
    assert list_warnings(PLAIN.write(payment=text)) == [STATUS]


def test_long_remark_with_a_usual_word() -> None:
    remark = "The deposit is paid back as soon as the empty crate returns."

    assert not list_warnings(PLAIN.write(remark=remark))


@pytest.mark.parametrize("text", ["09/02/2031", "2,796.00", "Total payable", "Due date", "Fax: 23"])
def test_other_text_as_the_way_of_payment(text: str) -> None:
    assert text in list_leftovers(PLAIN.write(payment=text))


@pytest.mark.parametrize("name", ["seller_address", "remark", "note"])
@pytest.mark.parametrize("text", ["Due date 23/02/2031", "See the waybill number", "Total payable"])
def test_label_in_a_free_text(name: str, text: str) -> None:
    leftovers = list_leftovers(PLAIN.write(**{name: text}))

    assert text in "\n".join(leftovers)


@BOTH
@pytest.mark.parametrize("wording", [*QUANTITY.wordings, *AMOUNT.wordings])
def test_address_with_the_word_of_a_label(invoice: MadeInvoice, wording: str) -> None:
    """Without a colon and with a short number, it is the number of a flat, in any language."""
    changed = invoice.write(seller_address=f"{wording} 5, Dock Road")

    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("wording", AMOUNT.wordings)
@pytest.mark.parametrize("value", [": 5", " 61.43", " 6,143", " 61 HUF", " 2031.05.08"])
def test_label_with_its_value_in_an_address(wording: str, value: str) -> None:
    line = f"{wording}{value}"

    assert line in list_leftovers(PLAIN.write(seller_address=line))


def test_unknown_label_below_the_address() -> None:
    assert "Fax: 23" in list_leftovers(PLAIN.write(buyer_tax_number="Fax: 23"))


@BOTH
@pytest.mark.parametrize("name", ["due", "total", "gross_total", "remark", "title", "note", "billing"])
def test_text_at_another_place(invoice: MadeInvoice, name: str) -> None:
    text = invoice.texts[name].text

    for distance in (-6, -3, 3, 5):
        assert text in list_leftovers(invoice.move(name, right=distance))
    for height in (-6, 5):
        assert text in list_leftovers(invoice.move(name, down=height))


@BOTH
@pytest.mark.parametrize(
    "stray",
    [
        Drawn(145.4, 500, "Paid"),
        Drawn(171, 439, "Paid"),
        Drawn(139.3, 120, "7", size=7),
        Drawn(255.9, 250, "7"),
        Drawn(349.4, 565, "7.00", "right"),
        Drawn(380, 25, "Discount"),
        Drawn(490.4, 571, "9.00", "right"),
        Drawn(654.7, 25, "Deposit", size=8.5),
        Drawn(654.7, 568, "9.00", "right", 8.5),
        Drawn(702.7, 25, "7", size=8.5),
        Drawn(757.9, 39, "Due"),
        Drawn(790, 570, "Cancelled", "right", 9),
        Drawn(20, 25, "Copy"),
    ],
)
def test_stray_text(invoice: MadeInvoice, stray: Drawn) -> None:
    assert stray.text in list_leftovers(invoice.add(stray))


@BOTH
def test_two_texts_at_one_place(invoice: MadeInvoice) -> None:
    """Nobody can tell which of them is the value."""
    copy = invoice.texts["due"]._replace(top=161.5, text="24/02/2031")

    assert "24/02/2031" in "\n".join(list_leftovers(invoice.add(copy)))


def test_stray_line_in_the_address() -> None:
    assert list_warnings(PLAIN.write(buyer_gap="7")) == ["parties_differ"]


@pytest.mark.parametrize("length", [30, 50, 65])
def test_long_name(length: int) -> None:
    name = "Mock of the Pretend Harbour ".ljust(length, "n")
    changed = PLAIN.write(buyer_name=name, consignee_name=name)

    assert read_fields(changed)["buyer_name"] == name
    assert not list_warnings(changed)


def test_unknown_language_without_amounts() -> None:
    """Zeros agree with every order of the amounts, so they prove nothing."""
    zero = "0.00"
    zeros = dict.fromkeys(AMOUNTS, zero)
    changed = replace(FOREIGN, items=(), rates=("P|Customs|0.00|0.00|0.00",))

    assert zero in list_leftovers(changed.write(**zeros, amount_barcode="* 0 . 0 0 *"))
