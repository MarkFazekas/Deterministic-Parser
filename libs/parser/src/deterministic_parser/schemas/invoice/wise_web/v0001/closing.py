"""Reads the terms, which stand beside the totals, and the bank details below them. Both may be missing."""

from itertools import pairwise
from math import inf, isclose
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table

TERMS = Label("terms", "TERMS")
BANK_DETAILS = Label("bank details", "BANK ACCOUNT DETAILS")
# From the top of one line to the top of the next, in units of the font size. In a text it is about 1.15, and twice
# as much around an empty line.
HEADING_DISTANCE = 1.7
HEADING_TOLERANCE = 0.2
LONGEST_DISTANCE = 2.6


def read_closing(document: Document, table: Table, lines: Sequence[Text], total_index: int) -> None:
    """Reads the lines from the first row of the totals on.

    The terms may go on below the total, also on the next page. Then only the label of the bank details tells where
    they end.
    """
    below_total = total_index + 1
    label, *beside = map(table.take_left_side, lines[:below_total])
    below = lines[below_total:]
    if not label:
        # Without terms, the first line below the total can only be the label of the bank details.
        _read_bank_details(document, below[_find_known_label(below) or 0 :])
        return
    document.label_by_place(label, TERMS)
    terms = list(filter(None, beside))
    above = terms[-1] if terms else None
    start = _find_bank_details(below, above)
    if start is None:
        # An unknown text at some distance could be anything.
        terms += _take_near_lines(below, above)
    else:
        terms += below[:start]
        _read_bank_details(document, below[start:])
    document.data.read("terms", *terms)


def _read_bank_details(document: Document, lines: Sequence[Text]) -> None:
    if len(lines) > 1:
        document.label_by_place(lines[0], BANK_DETAILS)
        document.data.read("bank_details", *lines[1:])


def _find_bank_details(lines: Sequence[Text], above: Text | None) -> int | None:
    """Finds the label by its wording, or else the only line with the distances of a heading."""
    start = _find_known_label(lines)
    if start is not None:
        return start
    pairs = zip((above, *lines), lines, strict=False)
    distances = [_measure_distance(*pair) for pair in pairs]
    # What is before a line, and what is after it.
    neighbours = enumerate(pairwise(distances))
    headings = [index for index, around in neighbours if _is_heading(*around)]
    return headings[0] if len(headings) == 1 else None


def _find_known_label(lines: Sequence[Text]) -> int | None:
    is_known = [BANK_DETAILS.is_known(line.text) for line in lines]
    return is_known.index(True) if any(is_known) else None


def _is_heading(before: float, after: float) -> bool:
    return before > LONGEST_DISTANCE and isclose(after, HEADING_DISTANCE, abs_tol=HEADING_TOLERANCE)


def _take_near_lines(lines: Sequence[Text], above: Text | None) -> list[Text]:
    """Takes the lines until the first large gap. The first line on a new page has no gap."""
    near: list[Text] = []
    for line in lines:
        distance = _measure_distance(above, line)
        if LONGEST_DISTANCE < distance < inf:
            break
        near.append(line)
        above = line
    return near


def _measure_distance(before: Text | None, after: Text) -> float:
    """Measures from top to top in units of the font size; nothing is near a line on another page."""
    if before is None or before.page != after.page:
        return inf
    return (after.top - before.top) / after.size
