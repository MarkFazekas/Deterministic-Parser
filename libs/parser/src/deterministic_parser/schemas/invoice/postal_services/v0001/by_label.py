"""Finds out by the known labels what each line between the title and the items is.

A line that a document does not have is left out, and the lines below it move up. The labels must be in the order of the
layout, and what stands below a label belongs to it.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.postal_services.v0001 import labels
from deterministic_parser.schemas.invoice.postal_services.v0001.columns import BLOCK_GAP
from deterministic_parser.schemas.invoice.postal_services.v0001.frame import HEAD_LINE, SAME_DISTANCE, is_near, is_run
from deterministic_parser.schemas.invoice.postal_services.v0001.sections import (
    ADDRESS_LABELS,
    BUYER_LABELS,
    DETAIL_LABELS,
    INLINE_LABELS,
    SELLER_LABELS,
    Head,
    Section,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.columns import Blocks, Row
    from deterministic_parser.schemas.invoice.postal_services.v0001.sections import Labels, Sections

    type Known = tuple[Label, Section]

# The highest tops of the three addresses, and of what stands below them. They are lower if a block needs more space.
ADDRESS_TOPS = (135.7, 207.7, 279.7)
END_TOP = 339.7


def read_labels(document: Document, blocks: Blocks) -> Head:
    """Finds the sections of all three blocks."""
    seller = list(_list_sections(document, blocks.seller, SELLER_LABELS))
    details = list(_list_sections(document, blocks.details, DETAIL_LABELS))
    buyer = list(_list_sections(document, blocks.buyer, BUYER_LABELS))
    return Head(
        _order(seller, SELLER_LABELS),
        _order(details, DETAIL_LABELS),
        _order(buyer, BUYER_LABELS) if _is_buyer_even(buyer) else {},
    )


def _order(sections: Sequence[Known], order: Labels) -> Sections:
    """Makes a mapping if the labels are in the order of the layout, and none is there twice."""
    places = [order.index(label) for label, _ in sections]
    return dict(sections) if places == sorted(set(places)) else {}


def _list_sections(document: Document, rows: Sequence[Row], known: Labels) -> Iterator[Known]:
    """Starts a section at each known label. One that has a line at a wrong edge is left out."""
    sections: list[Known | None] = []
    for row in rows:
        started = _start(document, row, known)
        if started or not sections:
            sections.append(started)
        elif sections[-1]:
            sections[-1] = _extend(*sections[-1], row)
    yield from filter(None, sections)


def _start(document: Document, row: Row, known: Labels) -> Known | None:
    if row.first is None:
        return None
    for label in known:
        if label.is_known(row.first.text):
            return _start_at(label, row.first, row.second)
    inline = document.split_label(row.first, *INLINE_LABELS)
    if inline is None or inline.rest is None or inline.label not in known:
        return None
    return inline.label, Section(inline.wording, [inline.rest])


def _start_at(label: Label, title: Text, beside: Text | None) -> Known | None:
    """Starts a section at its label. A text beside one that has its value below it belongs to nothing."""
    if beside is None:
        return label, Section(title, [])
    return (label, Section(title, [beside])) if _is_beside(label) else None


def _extend(label: Label, section: Section, row: Row) -> Known | None:
    """Adds a line to a section. It stands below the value, which is beside the label or below it."""
    line, other = _choose(label, row)
    if line is None or other:
        return None
    return label, Section(section.title, [*section.lines, line])


def _choose(label: Label, row: Row) -> tuple[Text | None, Text | None]:
    if _is_beside(label):
        return row.second, row.first
    return row.first, row.second


def _is_beside(label: Label) -> bool:
    """Tells whether the value of a label stands beside it."""
    return label == labels.BUYER_CODE or label in DETAIL_LABELS


def _is_buyer_even(sections: Sequence[Known]) -> bool:
    """Tells whether each part of the buyer stands where the ones above it say, and has no empty line."""
    end: float = 0
    lowest = END_TOP
    for label, section in sections:
        if label in ADDRESS_LABELS:
            top = max(ADDRESS_TOPS[ADDRESS_LABELS.index(label)], end + BLOCK_GAP)
        else:
            top = max(lowest, end + HEAD_LINE)
            lowest = 0
        is_at_place = is_near(section.title.top, top, SAME_DISTANCE)
        if not is_at_place or not _is_filled(section):
            return False
        end = section.bottom
    return True


def _is_filled(section: Section) -> bool:
    lines = [section.title, *section.lines]
    top = section.title.top
    beside = [line for line in section.lines if is_near(line.top, top, SAME_DISTANCE)]
    return is_run(lines[len(beside) :], HEAD_LINE)
