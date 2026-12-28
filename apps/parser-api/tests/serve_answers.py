"""Starts the service with a parser that gives the answers of this file, for what no real PDF brings about.

The shipped library cannot read a PDF completely before #55, and a fault of the parser itself is nothing to wait for.
"""

from datetime import date
from decimal import Decimal
from types import MappingProxyType
from typing import TYPE_CHECKING
from unittest.mock import patch

from deterministic_parser import Ambiguous, Complete, Incomplete, ParseResult
from deterministic_parser.result import (
    Box,
    FormField,
    Image,
    Leftover,
    Link,
    ParseWarning,
    SchemaMatch,
    SchemaVersion,
    VariableText,
)
from deterministic_parser_api import cli, endpoints, uploads
from pydantic import BaseModel

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser import Limits, SchemaLibrary

SCHEMA = SchemaVersion(document_type="invoice", name="made", version="0001")
BOX = Box(left=1, top=2, right=3.5, bottom=4)


class Invoice(BaseModel):
    """An output model."""

    total: Decimal
    issued: date


ISSUED = date(2026, 12, 27)
DATA = Invoice(total=Decimal("10.50"), issued=ISSUED)

ANSWERS: Mapping[bytes, ParseResult] = MappingProxyType(
    {
        b"complete": Complete(
            schema_version=SCHEMA,
            data=DATA,
            variable_texts=(VariableText(name="legal_notice", text="Café\n2nd line"),),
            warnings=(ParseWarning(code="hidden_text", message="Hidden", page=1, character_count=3),),
            images=(Image(page=1, box=BOX),),
            links=(Link(page=1, box=BOX, url=None),),
        ),
        b"incomplete": Incomplete(
            schema_version=SCHEMA,
            data={"total": Decimal("10.50")},
            leftovers=(Leftover(text="x", page=1, box=BOX),),
            form_fields=(FormField(name="note", text="y", page=None, box=None),),
            failure="KeyError",
        ),
        b"ambiguous": Ambiguous(matches=(SchemaMatch(schema_version=SCHEMA, data=DATA),) * 2),
    },
)


def answer(pdf: bytes, library: SchemaLibrary | None = None, limits: Limits | None = None) -> ParseResult:  # noqa: ARG001 -- the parser has them
    """Gives a prepared answer, or fails like a fault of the parser does: with the content in the message."""
    try:
        return ANSWERS[pdf]
    except KeyError:
        raise RuntimeError(pdf) from None


if __name__ == "__main__":
    with patch.object(endpoints, "parse_pdf", answer), patch.object(uploads, "LONGEST_PAUSE_SECONDS", 1):
        cli.main()
