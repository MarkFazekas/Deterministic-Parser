"""Checks that several tests share."""

from deterministic_parser import (
    DEFAULT_LIMITS,
    SHIPPED_LIBRARY,
    Complete,
    Limits,
    ParseResult,
    SchemaLibrary,
    UnreadableFile,
    UnreadableReason,
    parse_pdf,
    serialize_result,
)


def assert_unreadable(
    pdf: bytes,
    reason: UnreadableReason,
    library: SchemaLibrary = SHIPPED_LIBRARY,
    limits: Limits = DEFAULT_LIMITS,
) -> None:
    """Parses a file and expects the reason why it cannot be read."""
    answer = parse_pdf(pdf, library, limits)

    assert isinstance(answer, UnreadableFile)
    assert answer.reason == reason


def read_text(answer: Complete) -> object:
    """Returns the field `text` of the data."""
    return answer.data.model_dump()["text"]


def only[Part](parts: tuple[Part, ...]) -> Part:
    """Expects exactly one part."""
    assert len(parts) == 1, parts
    return parts[0]


def parse_as[Expected: ParseResult](expected: type[Expected], pdf: bytes, library: SchemaLibrary) -> Expected:
    """Parses a file and expects a status."""
    answer = parse_pdf(pdf, library)

    assert isinstance(answer, expected), serialize_result(answer)
    return answer
