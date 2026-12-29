"""Finds the items and the summary on all pages of a copy."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001 import summary as below
from deterministic_parser.schemas.invoice.billsoft.v0001.table import Row, find_rows

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Sheet


class Body(NamedTuple):
    """The items below the header of the table, and the summary."""

    header: Sequence[Text]
    rows: Sequence[Row]
    summary: below.Summary | None

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        yield from self.header
        if self.summary:
            yield from self.summary.list_labels()


def find_body(sheets: Sequence[Sheet]) -> Body:
    """Finds the parts. No item goes on at the next page, and the summary is only on the last one."""
    rows: list[Row] = []
    summary = None
    for sheet in sheets:
        lines = sheet.body.lines
        end = below.find_header(lines)
        # A last page with only the summary has no header for items.
        found = find_rows(sheet.header, lines[:end])
        rows += found
        if sheet.place.page == sheet.place.page_count:
            above, distance = sheet.last_repeated, sheet.to_summary
            if found:
                above, distance = found[-1].last_line, below.FROM_ROW
            summary = below.find_summary(above, distance, lines[end:])
    return Body(sheets[0].header, rows, summary)
