"""Reads the two addresses at the end, which stand side by side."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import SPACED_EDGE, USUAL_SIZE
from deterministic_parser.schemas.invoice.exotic_india.v0001.labels import (
    BILLING,
    CLEAR_LABELS,
    EXPORTER,
    claim_label,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import Frame

# From the top of one line to the top of the next.
TOTAL_TO_LABELS = 68.1
LABEL_TO_ADDRESS = 22.5
ADDRESS_LINE = 15
CELL_COUNT = 2


class Addresses(NamedTuple):
    """The labels of the addresses, and the lines below each of them."""

    exporter_label: Text
    billing_label: Text
    exporter: Sequence[Text]
    billing: Sequence[Text]


def find_labels(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the line with the two labels, or the end if there is none."""
    for place, line in enumerate(lines):
        if _has_labels(frame, line):
            return place
    return len(lines)


def find_addresses(frame: Frame, above: Text, lines: Sequence[Text]) -> Addresses | None:
    """Finds the addresses in the lines from the labels on, which stand below the total."""
    if not lines:
        return None
    first, *others = lines
    is_near = frame.is_at(above, first, TOTAL_TO_LABELS)
    if not is_near and not frame.starts_page(above, first):
        return None
    exporter_label, billing_label = first.cells
    return Addresses(
        exporter_label,
        billing_label,
        _take_block(frame, first, _take_exporter(frame, others)),
        _take_block(frame, first, _take_billing(frame, others)),
    )


def read_addresses(document: Document, addresses: Addresses, *, is_foreign: bool) -> None:
    """Reads each address whose label is clear."""
    if claim_label(document, addresses.exporter_label, EXPORTER, is_foreign=is_foreign):
        read_free_text(document, "exporter_address", addresses.exporter, clear=CLEAR_LABELS)
    if claim_label(document, addresses.billing_label, BILLING, is_foreign=is_foreign):
        read_free_text(document, "billing_address", addresses.billing, clear=CLEAR_LABELS)


def _has_labels(frame: Frame, line: Text) -> bool:
    cells = line.cells
    usual = [cell for cell in cells if frame.is_single(cell, USUAL_SIZE)]
    if len(cells) != CELL_COUNT or usual != list(cells):
        return False
    exporter, billing = cells
    is_at_end = frame.is_same(billing.right, frame.right, SPACED_EDGE)
    return is_at_end and frame.is_left(exporter)


def _take_exporter(frame: Frame, lines: Iterable[Text]) -> Iterator[Text]:
    """Takes the parts of the lines that belong to the address on the left."""
    for line in lines:
        for part in line.take_column_lines(right=frame.middle):
            if frame.is_left(part) and frame.is_single(part, USUAL_SIZE):
                yield part


def _take_billing(frame: Frame, lines: Iterable[Text]) -> Iterator[Text]:
    """Takes the parts of the lines that belong to the address on the right, which is aligned to the right."""
    for line in lines:
        for part in line.take_column_lines(left=frame.middle):
            is_at_end = frame.is_same(part.right, frame.right)
            if is_at_end and frame.is_single(part, USUAL_SIZE):
                yield part


def _take_block(frame: Frame, label: Text, lines: Iterable[Text]) -> Sequence[Text]:
    """Takes the lines that follow each other without a gap."""
    block: list[Text] = []
    before = label
    for line in lines:
        distance = ADDRESS_LINE if block else LABEL_TO_ADDRESS
        if not frame.continues(before, line, distance):
            break
        block.append(line)
        before = line
    return block
