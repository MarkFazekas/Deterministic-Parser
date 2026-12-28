"""Finds the columns of a table."""

from typing import TYPE_CHECKING

from deterministic_parser.text import SchemaError

if TYPE_CHECKING:
    from deterministic_parser.text import Text

# In units of the font size.
SAME_EDGE = 0.5


class Columns:
    """The columns of a table, which are known by the edges of their headers."""

    def __init__(self, header: Text, *names: str) -> None:
        """Takes the line with the headers, and a name for each of them from left to right."""
        cells = header.cells
        if len(cells) != len(names):
            message = f"The header of the table has {len(cells)} cells instead of {len(names)}"
            raise SchemaError(message)
        self._headers = dict(zip(names, cells, strict=True))

    def split(self, lines: Text) -> dict[str, Text]:
        """Returns the text of each column in one or more lines; it is empty where the column has nothing.

        A cell belongs to the column whose header has the same left edge or the same right edge. A cell that fits none,
        or more than one, is in no column, so that it becomes a leftover instead of a guess.
        """
        found: dict[str, list[Text]] = {name: [] for name in self._headers}
        for cell in lines.cells:
            fitting = self._find_fitting(cell)
            if len(fitting) == 1:
                found[fitting[0]].append(cell)
        return {name: lines.pick(cells) for name, cells in found.items()}

    def _find_fitting(self, cell: Text) -> list[str]:
        headers = self._headers.items()
        return [name for name, header in headers if _is_aligned(cell, header)]


def _is_aligned(cell: Text, header: Text) -> bool:
    from_left = abs(cell.left - header.left)
    from_right = abs(cell.right - header.right)
    return min(from_left, from_right) <= SAME_EDGE * header.size
