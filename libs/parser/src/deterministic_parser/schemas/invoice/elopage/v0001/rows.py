"""Puts together the texts that stand beside each other. Their middles are at the same height."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block, Frame

    Cells = Mapping[str, Block]
    Columns = Mapping[str, Sequence[Block]]

# In points of a page that is printed at its full size.
SAME_CENTRE = 0.8


def find_beside(frame: Frame, block: Block, others: Iterable[Block]) -> Block | None:
    """Finds the text beside another one."""
    for other in others:
        distance = abs(block.centre - other.centre)
        if block.page == other.page and distance <= SAME_CENTRE * frame.scale:
            return other
    return None


def match_rows(frame: Frame, key: str, columns: Columns) -> list[Cells]:
    """Puts together the cells of each row that has a text in every column. One column tells where the rows are."""
    rows: list[Cells] = []
    for block in columns[key]:
        row = {}
        for name, blocks in columns.items():
            cell = find_beside(frame, block, blocks)
            if cell:
                row[name] = cell
        if len(row) == len(columns):
            rows.append(row)
    return rows
