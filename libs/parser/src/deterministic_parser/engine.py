"""Reads one PDF with a library, without any protection against a file that hangs or crashes."""

from deterministic_parser.extraction import ExtractionError, extract
from deterministic_parser.library import SchemaLibrary
from deterministic_parser.limits import Limits
from deterministic_parser.result import NoReadableText, ParseResult, UnknownLayout, UnreadableFile


def read_pdf(
    pdf: bytes,
    library: SchemaLibrary,  # noqa: ARG001 -- it holds no schemas before #55
    limits: Limits,
) -> ParseResult:
    """Extracts the document and asks the schemas of the library."""
    try:
        document = extract(pdf, limits.max_pages)
    except ExtractionError as error:
        return UnreadableFile(reason=error.reason)
    return UnknownLayout() if document.has_text else NoReadableText()
