"""Tests of Invoice / DHL Duty: the words of a label in an address, a remark or the last sentence."""

from typing import TYPE_CHECKING

import pytest
from checks import list_words
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import AMOUNT, QUANTITY, SENTENCE_LABELS
from dhl_duty import BOTH, PLAIN, list_leftovers, list_warnings

if TYPE_CHECKING:
    from deterministic_parser.schema import Label
    from made_dhl_duty import MadeInvoice


@pytest.mark.parametrize("name", ["seller_address", "remark", "note"])
@pytest.mark.parametrize(
    "text", ["Due date 23/02/2031", "See the waybill number: 7", "Total payable", "Amount payable 9000"]
)
def test_label_in_a_free_text(name: str, text: str) -> None:
    leftovers = list_leftovers(PLAIN.write(**{name: text}))

    assert text in "\n".join(leftovers)


@pytest.mark.parametrize("name", ["remark", "note"])
@pytest.mark.parametrize("label", SENTENCE_LABELS)
def test_words_of_a_label_in_a_sentence(name: str, label: Label) -> None:
    """Anybody can write them there, in any language."""
    for words in list_words(label):
        for line in (f"See the {words} above", f"See {words}2031.05.05 here"):
            assert list_warnings(PLAIN.write(**{name: line})) == ["labelled_line_in_text"]


@BOTH
@pytest.mark.parametrize("wording", [*QUANTITY.wordings, *AMOUNT.wordings])
def test_address_with_the_word_of_a_label(invoice: MadeInvoice, wording: str) -> None:
    """Without a colon and with a short number, it is the number of a flat, in any language."""
    changed = invoice.write(seller_address=f"{wording} 5, Dock Road")

    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("wording", AMOUNT.wordings)
@pytest.mark.parametrize("printed", [": 5", " 61.43", " 6,143", " 61 HUF", " 2031.05.08"])
def test_label_with_its_value_in_an_address(wording: str, printed: str) -> None:
    line = f"{wording}{printed}"

    assert line in list_leftovers(PLAIN.write(seller_address=line))


def test_unknown_label_below_the_address() -> None:
    assert "Fax: 23" in list_leftovers(PLAIN.write(buyer_tax_number="Fax: 23"))
