"""Checks that several tests share."""

from deterministic_parser import (
    DEFAULT_LIMITS,
    SHIPPED_LIBRARY,
    Limits,
    SchemaLibrary,
    UnreadableFile,
    UnreadableReason,
    parse_pdf,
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
