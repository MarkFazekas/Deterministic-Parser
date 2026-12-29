"""Reads a VAT number behind its label, which the seller and the buyer have in the same form."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import parse_code
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import VAT
from deterministic_parser.schemas.invoice.linkedin.v0001.wrapping import is_wrapped, join_code

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text


def read_vat_number(document: Document, name: str, lines: Sequence[Text], right: float) -> bool:
    """Reads a text such as "VAT: EX000000014", whose number starts on the next line if it is long."""
    if not lines or not is_wrapped(lines, right):
        return False
    first, *others = lines
    found = document.split_label(first, VAT)
    if found is None or found.rest is None:
        return False
    parts = [part for part in (found.rest, *others) if part]
    number = join_code(parts, right)
    code = parse_code(number or "")
    # The lines are read, but the field has the joined number.
    answer = document.data.read(name, *parts, convert=lambda _: code)
    return answer is not None and document.label(found.wording, VAT)
