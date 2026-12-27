"""Tests of the parse operation."""

import os
from collections.abc import Callable
from itertools import repeat
from time import monotonic

import pytest
from deterministic_parser import (
    DEFAULT_LIMITS,
    SHIPPED_LIBRARY,
    Limits,
    NoReadableText,
    SchemaLibrary,
    UnknownLayout,
    UnreadableFile,
    UnreadableReason,
    parse_pdf,
)
from made_pdfs import HELLO, encrypt, make_hanging_pdf, make_pdf, make_stream

MEGABYTE = 1024 * 1024


class CrashingLibrary(SchemaLibrary):
    """Ends the process that receives it, like a fault in native code."""

    def __reduce__(self) -> tuple[Callable[[], None], tuple[()]]:  # noqa: WPS603 -- pickle has no simpler hook
        """Makes the receiver call `abort` instead of building the library."""
        return os.abort, ()


def assert_unreadable(
    pdf: bytes,
    reason: UnreadableReason,
    library: SchemaLibrary = SHIPPED_LIBRARY,
    limits: Limits = DEFAULT_LIMITS,
) -> None:
    answer = parse_pdf(pdf, library, limits)

    assert isinstance(answer, UnreadableFile)
    assert answer.reason == reason


def test_unknown_layout() -> None:
    assert parse_pdf(make_pdf(HELLO), SchemaLibrary()) == UnknownLayout()


@pytest.mark.parametrize("drawing", [b"", b"0 0 100 100 re f", b"BT /F1 12 Tf 72 700 Td (  ) Tj ET"])
def test_no_readable_text(drawing: bytes) -> None:
    assert parse_pdf(make_pdf(drawing)) == NoReadableText()


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (b"", UnreadableReason.EMPTY),
        (b"\x89PNG\r\n\x1a\n", UnreadableReason.NOT_A_PDF),
        (make_pdf(HELLO)[:400], UnreadableReason.DAMAGED),
        (encrypt(make_pdf(HELLO), "secret"), UnreadableReason.ENCRYPTED),
        (make_pdf(HELLO) + bytes(10 * MEGABYTE), UnreadableReason.TOO_LARGE),
        (make_pdf(*repeat(HELLO, 101)), UnreadableReason.TOO_MANY_PAGES),
    ],
    ids=["empty", "not a PDF", "cut off", "encrypted", "over 10 MB", "over 100 pages"],
)
def test_unreadable_file(pdf: bytes, reason: UnreadableReason) -> None:
    assert_unreadable(pdf, reason)


def test_file_at_the_limits_is_read() -> None:
    size = 10 * MEGABYTE
    filler = make_stream(bytes(size - 50_000))
    pdf = make_pdf(*repeat(HELLO, 100), extra={1000: filler})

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


def test_encrypted_file_without_password_is_read() -> None:
    assert parse_pdf(encrypt(make_pdf(HELLO), "")) == UnknownLayout()


def test_hanging_file_is_stopped() -> None:
    started = monotonic()

    assert_unreadable(make_hanging_pdf(), UnreadableReason.TIMEOUT, limits=Limits(max_seconds=3))

    assert monotonic() - started < 10


def test_time_limit_by_default() -> None:
    assert DEFAULT_LIMITS.max_seconds == 30


def test_crash_is_a_result() -> None:
    assert_unreadable(make_pdf(HELLO), UnreadableReason.CRASHED, library=CrashingLibrary())
