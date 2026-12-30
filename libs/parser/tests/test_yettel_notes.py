"""Tests of Invoice / Yettel: the QR code, the letters with another name, and the texts that are no data."""

import re

import pytest
from checks import only
from deterministic_parser.schemas.invoice.yettel.v0001.labels import LANGUAGES
from made_yettel_pages import TINY, MadeBill, Stray, make_qr_code
from yettel import (
    BOTH,
    PLAIN,
    edit,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_one_item,
    with_stray,
)

CODE = make_qr_code()
FIRST_LINES = CODE[:4]
WITH_CODE = vary(PLAIN, qr_code=CODE)


@BOTH
def test_qr_code(bill: MadeBill) -> None:
    """The letters of the code come back nowhere, and cause no warning."""
    assert read_complete(vary(bill, qr_code=CODE)) == read_complete(bill)


@pytest.mark.parametrize(
    "code",
    [
        CODE[:-1],
        (*FIRST_LINES, "A" * 44, *CODE[5:]),
        ("A" * 45,) * 12,
        ("PAG" * 15,) * 12,
        (*CODE[:-1], "A" * 45),
    ],
    ids=["a line less", "a short line", "no square", "words", "dark below"],
)
def test_letters_that_are_no_qr_code(code: tuple[str, ...]) -> None:
    leftovers = list_leftovers(vary(PLAIN, qr_code=code))

    assert set(code) <= set(leftovers)


def test_qr_code_in_another_font() -> None:
    """A reader can see letters in any other font."""
    assert CODE[0] in list_leftovers(vary(WITH_CODE, symbol_font="Courier"))


def test_text_beside_the_qr_code() -> None:
    stray = Stray(1, 570, 330, "7", TINY)

    assert "7" in list_leftovers(with_stray(WITH_CODE, stray))


def test_known_labels_with_misnamed_letters() -> None:
    """The files name the letters with a double accent as others, so such a label is known in both forms."""
    wordings = [label.wordings for label in LANGUAGES.labels]
    misnamed = [known for known in wordings if len(known) > 2]

    assert misnamed
    for _, printed, in_file in misnamed:
        pattern = re.sub("[\u00f5\u00fb]", ".", in_file)
        assert pattern != in_file
        assert re.match(pattern, printed)


@pytest.mark.parametrize("letter", ["\u00f5", "\u00fb", "\u00d5", "\u00db"])
def test_misnamed_letters_in_data(letter: str) -> None:
    """The file names these letters wrongly, so the text stays as it is there, with one warning."""
    name = f"Lamp{letter} Placeholder"
    bill = edit(with_one_item(PLAIN, name=f"H{letter}rn"), "Sample Placeholder", name)

    assert read_fields(bill)["buyer_name"] == name
    assert list_warnings(bill) == ["doubtful_letters"]


@BOTH
def test_texts_that_can_be_missing(bill: MadeBill) -> None:
    texts = dict.fromkeys(("signature", "program", "intro", "notice"), "")
    short = vary(bill, caption=(), mark=(), **texts)
    answer = read_complete(vary(short, notes=bill.notes[:1]))

    assert only(answer.variable_texts).name == "page_numbers"
    assert answer.data.model_dump()["buyer_tax_number"] == "00000619-0-00"


@pytest.mark.parametrize("name", ["signature", "program", "intro", "notice"])
@pytest.mark.parametrize("text", ["CANCELLED", "This invoice is void", "Already paid"])
def test_state_in_other_texts(name: str, text: str) -> None:
    assert "unknown_message" in list_warnings(vary(PLAIN, **{name: text}))


@pytest.mark.parametrize("name", ["signature", "program", "intro", "notice"])
def test_label_in_other_texts(name: str) -> None:
    """A known label shows that the text is another part of the document."""
    text = "The closing balance is 7"

    assert text in list_leftovers(vary(PLAIN, **{name: text}))


@pytest.mark.parametrize("text", ["Paid", "This bill is cancelled and no longer valid at all."])
def test_state_in_notes(text: str) -> None:
    bill = vary(PLAIN, notes=(*PLAIN.notes, text))

    assert list_warnings(bill) == ["unknown_message"]


def test_direct_debit_of_another_customer() -> None:
    """The billing ID is a part of the number."""
    bill = vary(PLAIN, notes=(PLAIN.notes[0], "Your ID for direct debit: 0900073200"))

    assert list_warnings(bill) == ["contradictory_number"]


def test_notes_without_tax_number() -> None:
    bill = vary(PLAIN, notes=PLAIN.notes[1:])

    assert read_fields(bill)["direct_debit_id"] == "0900073100"
    assert list_warnings(bill) == ["part_missing"]


@pytest.mark.parametrize("line", ["Your tax number: Paid", "Your tax number: 00000619-0-00 7", "Your fax number: 7731"])
def test_tax_number_in_another_form(line: str) -> None:
    """Without a known label or a number the line is a note, and the number is missed."""
    _, *others = PLAIN.notes

    assert line in list_leftovers(vary(PLAIN, notes=(line, *others)))
