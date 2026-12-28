"""Turns born-digital PDFs into structured data with a library of versioned schemas.

The parts of a result are in `deterministic_parser.result`.
"""

from deterministic_parser.library import SHIPPED_LIBRARY, SchemaLibrary
from deterministic_parser.limits import DEFAULT_LIMITS, Limits
from deterministic_parser.parsing import parse_pdf
from deterministic_parser.result import (
    Ambiguous,
    Complete,
    Incomplete,
    NoReadableText,
    ParseResult,
    UnknownLayout,
    UnreadableFile,
    UnreadableReason,
    serialize_result,
)
from deterministic_parser.stopping import ParseStoppedError, ParseStopper

__all__ = [
    "DEFAULT_LIMITS",
    "SHIPPED_LIBRARY",
    "Ambiguous",
    "Complete",
    "Incomplete",
    "Limits",
    "NoReadableText",
    "ParseResult",
    "ParseStoppedError",
    "ParseStopper",
    "SchemaLibrary",
    "UnknownLayout",
    "UnreadableFile",
    "UnreadableReason",
    "parse_pdf",
    "serialize_result",
]
