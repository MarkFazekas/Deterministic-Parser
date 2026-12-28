"""Tests of the parse operation: how a schema finds text and claims labels and fixed text."""

from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

DUE = draw_lines("Pay until", "2026-01-02")
DUE_LABEL = 'Label("due date", "Due date", "Payable by"),'
# A font whose codes A, B and C mean the ligature fi, the letter x and nothing.
LIGATURE_FONT = MappingProxyType(
    {
        1000: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 1001 0 R >>",
        1001: make_stream(
            b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
            b"4 beginbfchar <41> <FB01> <42> <0078> <43> <0003> <44> <F0B7> endbfchar endcmap end"
        ),
    }
)


def make_ligature_pdf(codes: str) -> bytes:
    drawing = draw_text(50, 100, codes).replace(b"/F1", b"/L1")
    font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> /L1 1000 0 R >>"
    return make_pdf(drawing, extra=dict(LIGATURE_FONT), resources=font)


def test_unknown_wording_at_a_certain_place_is_a_label(make_library: MakeLibrary) -> None:
    body = """
        document.label_by_place(page.lines[0], LABELS[0])
        document.data.read("text", page.lines[1])
    """

    library = make_library({"first": body}, labels=DUE_LABEL)
    answer = parse_as(Complete, make_pdf(DUE), library)

    warning = only(answer.warnings).model_dump()
    message = '"Pay until" is not a known wording of the label "due date"; its place says what it is.'
    # The widths of the letters in Helvetica add up to 3835 thousandths of the font size.
    place = {"left": 50, "top": 92.07, "right": 88.35, "bottom": 102.07}
    assert warning.pop("box") == pytest.approx(place)
    assert warning == {
        "code": "unknown_label",
        "message": message,
        "page": 1,
        "character_count": None,
        "label": "due date",
        "text": "Pay until",
    }


def test_known_wording_causes_no_warning(make_library: MakeLibrary) -> None:
    body = """
        document.label_by_place(page.lines[0], LABELS[0])
        document.label(page.lines[1], LABELS[0])
    """
    pdf = make_pdf(draw_lines("Due date", "Payable by"))
    library = make_library({"first": body}, labels=DUE_LABEL)

    assert parse_as(Complete, pdf, library).warnings == ()


def test_unknown_wording_at_unsure_place_is_a_leftover(make_library: MakeLibrary) -> None:
    body = """
        assert document.label(page.lines[0], LABELS[0]) is False
        document.data.read("text", page.lines[1])
    """

    library = make_library({"first": body}, labels=DUE_LABEL)
    answer = parse_as(Incomplete, make_pdf(DUE), library)

    assert answer.failure is None
    assert [leftover.text for leftover in answer.leftovers] == ["Pay until"]
    assert answer.warnings == ()


def test_missing_text_is_not_claimed(make_library: MakeLibrary) -> None:
    body = """
        nothing = page.within(top=500)
        assert not document.label(nothing, LABELS[0])
        assert not document.label_by_place(page.find_words("missing"), LABELS[0])
        assert not document.fixed_text(page, "missing")
        assert document.data.read("total", nothing, None, convert=Decimal) is None
        assert (nothing.text, nothing.lines, nothing.cells) == ("", (), ())
        document.variable_text("notice", nothing)
        document.data.read("text", page)
    """

    library = make_library({"first": body}, labels=DUE_LABEL)
    answer = parse_as(Complete, make_pdf(DUE), library)

    assert answer.data.model_dump() == {"text": "Pay until\n2026-01-02", "total": None, "rows": ()}
    assert answer.variable_texts == ()


@pytest.mark.parametrize(
    ("drawing", "wording", "expected"),
    [
        (draw_text(50, 100, "Subtotal Total"), "Total", "text.left > 80"),
        (draw_text(50, 100, "Subtotal"), "total", "text is None"),
        (draw_text(50, 100, "Total:5"), "Total", 'text.text == "Total"'),
        (draw_lines("Total") + draw_lines("5", left=90), "Total", 'text.text == "Total"'),
        (draw_lines("Due", "date"), "Due date", r'text.text == "Due\ndate"'),
        (draw_text(50, 100, "Total due"), "", "text is None"),
    ],
    ids=["second", "inside a word", "before a sign", "before a gap", "over two lines", "empty"],
)
def test_wording_is_found_as_whole_words(
    make_library: MakeLibrary, drawing: bytes, wording: str, expected: str
) -> None:
    body = f"""
        text = page.find_words("{wording}")
        assert {expected}
        document.data.read("text", page)
    """

    parse_as(Complete, make_pdf(drawing), make_library({"first": body}))


def test_longest_wording_of_a_label_is_found(make_library: MakeLibrary) -> None:
    labels = 'Label("total", "Total", "Total due", "Sum"), Label("longer total", "Total due")'
    body = """
        document.label(page.find_words(LABELS[0]), LABELS[1])
        document.data.read("text", page.search("[0-9]+"))
    """

    pdf = make_pdf(draw_lines("Total due 5"))
    parse_as(Complete, pdf, make_library({"first": body}, labels=labels))


def test_pattern_is_searched_in_the_text(make_library: MakeLibrary) -> None:
    body = r"""
        assert page.search("x") is None
        assert page.search("[0-9]*") is None
        assert page.search(r"\sdate\s").text == "date"
        document.data.read("text", page.search(r"Due date\n\d+"))
    """

    pdf = make_pdf(draw_lines("Due date", "17"))
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "Due date\n17"


def test_ligature_equals_its_letters(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.fixed_text(page, "fix")'})

    parse_as(Complete, make_ligature_pdf("AB"), library)


def test_data_keeps_the_original_characters(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page.search("fix"))'})

    answer = parse_as(Complete, make_ligature_pdf("AB"), library)

    assert read_text(answer) == "\N{LATIN SMALL LIGATURE FI}x"


def test_part_of_a_ligature_is_not_a_word(make_library: MakeLibrary) -> None:
    body = 'assert page.find_words("f") is None\ndocument.data.read("text", page)'

    parse_as(Complete, make_ligature_pdf("AB"), make_library({"first": body}))


def test_character_without_unicode_value_is_a_leftover(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page)'})

    answer = parse_as(Incomplete, make_ligature_pdf("BCB"), library)

    assert answer.data == {"text": "xx"}
    assert [leftover.text for leftover in answer.leftovers] == ["\x03"]


def test_bullet_of_word_can_be_claimed(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page)'})

    parse_as(Complete, make_ligature_pdf("DB"), library)


def test_text_is_in_reading_order(make_library: MakeLibrary) -> None:
    raised = b"BT /F1 10 Tf 50 742 Td (x) Tj 5 Ts /F1 6 Tf (2) Tj ET "
    upwards = b"BT /F1 10 Tf 0 1 -1 0 20 400 Tm (side note) Tj ET "
    lines = draw_text(50, 130, "last"), draw_text(120, 101, "right")
    drawing = b"".join((upwards, *lines, raised))

    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": 'document.data.read("text", page)'}))

    assert read_text(answer) == "x2 right\nlast\nside note"


def test_word_gaps_come_from_the_coordinates(make_library: MakeLibrary) -> None:
    drawing = b"BT /F1 10 Tf 50 742 Td [(No) -300 (space) 20 (s here) 0 ( )] TJ ET"

    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": 'document.data.read("text", page)'}))

    assert read_text(answer) == "No spaces here"


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_turned_page_reads_as_it_is_seen(make_library: MakeLibrary, rotation: int) -> None:
    body = """
        document.data.read("text", page.within(top=95, bottom=125))
        assert (round(page.left), page.top < 110 < page.bottom) == (60, True)
    """
    # The page is seen from the top left corner of its crop box, 20 points inside the paper.
    matrix, corner = {
        90: ("0 1 -1 0", "130 80"),
        180: ("-1 0 0 -1", "515 130"),
        270: ("0 -1 1 0", "465 762"),
    }[rotation]
    drawing = f"BT /F1 10 Tf {matrix} {corner} Tm (Hello) Tj ET".encode()
    pdf = make_pdf(drawing).replace(
        b"/MediaBox [0 0 595 842]", b"/MediaBox [0 0 595 842] /CropBox [20 20 575 822] /Rotate %d" % rotation
    )

    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "Hello"


TABLE_HEADER = draw_lines("Text", left=50) + draw_lines("Amount", left=200)


def test_cell_that_fits_two_columns_is_a_leftover(make_library: MakeLibrary) -> None:
    # The parts of the first row are so close that they are one cell. The second row lies between the columns.
    first_row = draw_text(50, 115, "A long text that ends just before the") + draw_text(215, 115, "9.50")
    pdf = make_pdf(TABLE_HEADER + first_row + draw_text(120, 130, "7.50"))
    body = """
        header, *lines = page.lines
        document.fixed_text(header, "Text Amount")
        columns = Columns(header, "text", "total")
        for line in lines:
            cells = columns.split(line)
            assert not cells["text"] and not cells["total"]
    """

    answer = parse_as(Incomplete, pdf, make_library({"first": body}))

    assert answer.failure is None
    assert [leftover.page for leftover in answer.leftovers] == [1, 1]


def test_table_with_other_columns_is_refused(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'Columns(page, "text", "tax", "total")'})

    answer = parse_as(Incomplete, make_pdf(TABLE_HEADER), library)

    assert "has 2 cells instead of 3" in str(answer.failure)


# In Helvetica each of these ends at 330 or 385, where the headers of the quantity and of the net amount end.
ITEM = draw_text(50, 100, "Item")
NET_HEADER = draw_text(291.09, 100, "Quantity") + draw_text(369.44, 100, "Net")
NET_ROW = ITEM + NET_HEADER + draw_text(324.44, 115, "2")
CENTRED_HEADER = ITEM + draw_text(239, 100, "QTY")
LONG_TEXT = draw_text(50, 115, "Steel bracket with four holes, grey, box")


@pytest.mark.parametrize(
    ("drawing", "expected"),
    [
        (NET_ROW + draw_text(338.3, 115, "100 812.50"), ["2 100 812.50"]),
        (NET_ROW + draw_text(329.96, 115, "1 100 812.50"), ["21 100 812.50"]),
        (
            CENTRED_HEADER + LONG_TEXT + draw_text(230, 115, "1250.75"),
            ["Steel bracket with four holes, grey, box 1250.75"],
        ),
    ],
    ids=["small gap", "no gap", "centred"],
)
def test_two_values_are_never_one(
    make_library: MakeLibrary,
    drawing: bytes,
    expected: list[str],
) -> None:
    body = """
        header, line = page.lines
        document.variable_text("header", header)
        names = ("item", "quantity", "net")[: len(header.cells)]
        for name, cell in Columns(header, *names).split(line).items():
            document.data.add_row("rows").read("text", cell) if cell else None
    """

    answer = parse_as(Incomplete, make_pdf(drawing), make_library({"first": body}))

    assert answer.failure is None
    assert [leftover.text for leftover in answer.leftovers] == expected


def test_wide_value_beside_other_headers_is_read(make_library: MakeLibrary) -> None:
    body = """
        header, line = page.lines
        document.variable_text("header", header)
        document.data.read("text", Columns(header, "item", "quantity").split(line)["item"])
    """

    pdf = make_pdf(CENTRED_HEADER + LONG_TEXT)
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "Steel bracket with four holes, grey, box"
