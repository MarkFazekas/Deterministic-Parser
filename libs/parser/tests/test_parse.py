"""Tests of the parse operation: what it says about a file."""

import zlib
from itertools import repeat

import pytest
from checks import assert_unreadable
from deterministic_parser import NoReadableText, SchemaLibrary, UnknownLayout, UnreadableReason, parse_pdf
from made_pdfs import DRAWING, FORM, HELLO, draw_lines, encrypt, make_pdf, make_stream

MEGABYTE = 1024 * 1024
CORRUPT = b"broken%b" % zlib.compress(HELLO)
HELLO_PDF = make_pdf(HELLO)
# Codes of 9 bits: clear the table, B, and 400, which is not in the table yet.
CORRUPT_LZW = bytes.fromhex("8010b200")


def test_unknown_layout() -> None:
    assert parse_pdf(HELLO_PDF, SchemaLibrary()) == UnknownLayout()


@pytest.mark.parametrize("drawing", [b"", b"0 0 100 100 re f", b"BT /F1 12 Tf 72 700 Td (  ) Tj ET"])
def test_no_readable_text(drawing: bytes) -> None:
    assert parse_pdf(make_pdf(drawing)) == NoReadableText()


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (b"", UnreadableReason.EMPTY),
        (b"\x89PNG\r\n\x1a\n", UnreadableReason.NOT_A_PDF),
        (HELLO_PDF[:400], UnreadableReason.DAMAGED),
        (encrypt(HELLO_PDF, "secret"), UnreadableReason.ENCRYPTED),
        (HELLO_PDF + bytes(10 * MEGABYTE), UnreadableReason.TOO_LARGE),
        (make_pdf(*repeat(HELLO, 251)), UnreadableReason.TOO_MANY_PAGES),
    ],
    ids=["empty", "not a PDF", "cut off", "encrypted", "over 10 MB", "over 250 pages"],
)
def test_unreadable_file(pdf: bytes, reason: UnreadableReason) -> None:
    assert_unreadable(pdf, reason)


@pytest.mark.own_process
def test_file_at_the_limits_is_read() -> None:
    size = 10 * MEGABYTE
    filler = make_stream(bytes(size - 100_000))
    pages = [draw_lines(f"Page {number}") for number in range(250)]
    pdf = make_pdf(*pages, extra={1000: filler})

    assert parse_pdf(pdf.ljust(size)) == UnknownLayout()


def test_page_without_its_text_is_damaged() -> None:
    pdf = bytearray(make_pdf(HELLO, HELLO))
    text_start = pdf.rindex(b"\nstream\n") + len(b"\nstream\n")
    pdf[text_start] = 0

    assert_unreadable(bytes(pdf), UnreadableReason.DAMAGED)


def test_document_without_a_page_is_damaged() -> None:
    lost_second_page = make_pdf(HELLO, HELLO).replace(b"12 0 R", b"99 0 R")

    assert_unreadable(lost_second_page, UnreadableReason.DAMAGED)
    assert_unreadable(make_pdf(), UnreadableReason.DAMAGED)


@pytest.mark.parametrize(
    ("resources", "extra"),
    [
        (DRAWING, {1000: make_stream(CORRUPT, b"%b /Filter /FlateDecode" % FORM)}),
        (DRAWING, {1000: make_stream(CORRUPT_LZW, b"%b /Filter /LZWDecode" % FORM)}),
        (DRAWING, {1000: make_stream(b"/X0 Do", b"%b /Resources << /XObject << /X0 1001 0 R >> >>" % FORM)}),
        (DRAWING, {1000: make_stream(HELLO, b"/Type /XObject /Subtype /Form")}),
        (DRAWING, {}),
        (b"/Font << /F1 1000 0 R >>", {}),
    ],
    ids=["corrupt", "corrupt LZW", "nested and missing", "without a size", "missing", "missing font"],
)
def test_lost_resource_is_damage(resources: bytes, extra: dict[int, bytes]) -> None:
    drawing = b"%b /X0 Do" % HELLO
    pdf = make_pdf(drawing, extra=extra, resources=resources)

    assert_unreadable(pdf, UnreadableReason.DAMAGED)


def test_drawing_that_draws_itself_is_read() -> None:
    itself = make_stream(b"/X0 Do", b"%b /Resources << %b >>" % (FORM, DRAWING))
    pdf = make_pdf(b"%b /X0 Do" % HELLO, extra={1000: itself}, resources=DRAWING)

    assert parse_pdf(pdf) == UnknownLayout()


def test_kind_of_a_drawing_may_be_a_reference() -> None:
    form = make_stream(HELLO, b"/Subtype 1001 0 R /BBox [0 0 595 842]")
    image = make_stream(b"x", b"/Subtype 1001 0 R /Width 1 /Height 1")
    form_pdf = make_pdf(b"/X0 Do", extra={1000: form, 1001: b"/Form"}, resources=DRAWING)
    image_pdf = make_pdf(b"/X0 Do", extra={1000: image, 1001: b"/Image"}, resources=DRAWING)

    assert parse_pdf(form_pdf) == UnknownLayout()
    assert parse_pdf(image_pdf) == NoReadableText()


def test_compressed_stream_may_be_empty() -> None:
    empty = make_stream(b"", b"%b /Filter /FlateDecode" % FORM)
    drawing = b"%b /X0 Do" % HELLO
    with_empty_form = make_pdf(drawing, extra={1000: empty}, resources=DRAWING)
    # Object 11 is the content of the first page.
    empty_page = make_pdf(b"", extra={11: make_stream(b"", b"/Filter /FlateDecode")})

    assert parse_pdf(with_empty_form) == UnknownLayout()
    assert parse_pdf(empty_page) == NoReadableText()


def test_encrypted_file_without_password_is_read() -> None:
    assert parse_pdf(encrypt(HELLO_PDF, "")) == UnknownLayout()
