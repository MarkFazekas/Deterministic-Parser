"""Reads the title, which says what kind of document this is."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.labels import TITLE
from deterministic_parser.schemas.invoice.billzone.v0001.places import is_near
from deterministic_parser.schemas.invoice.billzone.v0001.reader import LONGEST_GAP, is_wording

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

# The words before the first slash.
FIRST_WORDING = r"^[^/]+(?=\s/)"
SECOND_SIZE = 17.5
SIZE_TOLERANCE = 0.3


class Title(NamedTuple):
    """The title and its two wordings."""

    whole: Text
    first: Text
    second: Text


def split_title(cell: Text) -> Title | None:
    """Splits the title at its slash, or returns nothing if it does not have the form of two wordings."""
    first = cell.search(FIRST_WORDING)
    if first is None or not is_wording(first):
        return None
    second = cell.leave_out(first)
    is_beside = 0 < second.left - first.right <= LONGEST_GAP * first.size
    is_small = is_near(second.size, SECOND_SIZE, SIZE_TOLERANCE)
    is_clear = is_beside and is_small and is_wording(second)
    return Title(cell, first, second) if is_clear else None


def read_title(reader: Reader, title: Title) -> None:
    """Reads the title as it is printed. Only a known English wording tells the kind."""
    document = reader.document
    document.data.read("title", title.whole)
    if TITLE.first.is_known(title.first.text):
        document.data.derive("kind", "invoice")
        return
    message = f'The title "{title.whole.text}" does not say for certain what kind of document it is, so `kind` is empty; it may be a proforma or a credit note.'
    document.warn("unknown_kind", message, title.whole)
