"""Reads the invoices and credit notes that Digistore24 makes for its sellers.

From top to bottom: the seller and the buyer, the title with the numbers of the document, a table with a discount that
may continue on the next pages, three totals, and notes. Each page ends with details of the seller and its number.
"""

from dataclasses import replace
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.digistore24.v0001.below import read_below
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import find_heading
from deterministic_parser.schemas.invoice.digistore24.v0001.furniture import read_furniture
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.digistore24.v0001.model import Digistore24Data
from deterministic_parser.schemas.invoice.digistore24.v0001.table import (
    Table,
    drop_repeated_headers,
    find_header,
    read_header,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.top import (
    read_numbers,
    read_parties,
    read_title,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.totals import warn_about_kind

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Heading
    from deterministic_parser.schemas.invoice.digistore24.v0001.labels import Kind


def read(document: Document) -> None:
    """Reads the invoice from top to bottom."""
    heading = find_heading(document.pages[0])
    if heading is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    lines, flow = read_furniture(document, heading.frame)
    heading = heading._replace(frame=replace(heading.frame, flow=flow))
    header = find_header(heading.frame, lines)
    kind = _read_top(document, heading, lines[:header])
    table = Table(heading.frame, lines[header])
    read_header(document, table, lines[header - 1])
    below = drop_repeated_headers(document, table, lines[header + 1 :])
    totals = read_below(document, table, below)
    warn_about_kind(document, kind, totals)


def _read_top(document: Document, heading: Heading, lines: Sequence[Text]) -> Kind | None:
    """Reads what is above the table, and returns the kind of the document if it is known."""
    frame, title = heading
    first_page = [line for line in lines if line.page == title.page]
    above = [line for line in first_page if line.top < title.top]
    read_parties(document, frame, above, title)
    kind = read_title(document, title)
    read_numbers(document, frame, lines[len(above) :], kind)
    return kind


SCHEMA = Schema(model=Digistore24Data, read=read, labels=LABELS)
