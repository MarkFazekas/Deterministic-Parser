"""Finds the header of a table, also where it is printed again at the top of a page."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import split_row
from deterministic_parser.schemas.invoice.postal_services.v0001.values import squash

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells, Columns

    type Labels = Mapping[str, Label]


class Header(NamedTuple):
    """The lines of a header, and the text of each column, which can go on at the second line."""

    lines: Sequence[Text]
    cells: Cells
    # The headers of the same table on the next pages.
    repeated: Sequence[Text] = ()


def split_header(line: Text, columns: Columns) -> Cells:
    """Splits a line of a header, which has no digit."""
    return {} if line.search("[0-9]") else split_row(line, columns)


def join_header(page: Text, first: Cells, second: Cells) -> Cells:
    """Puts the two lines of each column together."""
    joined = {**first, **second}
    for name in first.keys() & second.keys():
        lines = (first[name], second[name])
        joined[name] = page.pick(lines)
    return joined


def is_same(lines: Sequence[Text], header: Sequence[Text]) -> bool:
    """Tells whether the lines at the top of a page are a header again."""
    first = lines[: len(header)]
    printed = [squash(line.text) for line in first]
    return printed == [squash(line.text) for line in header]


def claim_header(claims: Claims, header: Header, labels: Labels) -> bool:
    """Claims the header, and tells whether each column has the right label."""
    texts = [header.cells.get(name) for name in labels]
    # Every label is claimed, also if one of them is wrong.
    pairs = zip(texts, labels.values(), strict=True)
    known = [claims.label(text, label) for text, label in pairs]
    if not all(known):
        return False
    for line in header.repeated:
        claims.document.fixed_text(line, line.text)
    return True
