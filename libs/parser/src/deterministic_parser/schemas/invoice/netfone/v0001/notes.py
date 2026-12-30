"""Reads what stands below the amount to pay: a footnote, a notice and the legal lines. Each of them can be missing."""

from itertools import takewhile
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    FOOTNOTE,
    LEGAL,
    NOTICE,
    PAGE_MIDDLE,
    TEXT_LEFT,
    follows,
    is_centered,
    starts_at,
    take_run,
)
from deterministic_parser.schemas.invoice.netfone.v0001.labels import FOOTNOTE as FOOTNOTE_LABEL
from deterministic_parser.schemas.invoice.netfone.v0001.labels import STATUS
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims

    type Lines = Sequence[Text]
    type Notes = Mapping[str, Sequence[Text]]

# The space above and below the frame of a page.
MARGINS = (28.3, 35)


class Part(NamedTuple):
    """The size and the place of a part, the distance between its lines and the one from what stands above it."""

    size: float
    is_centered: bool
    line_distance: float
    distances: Mapping[str, float]

    def has(self, line: Text) -> bool:
        """Tells whether a line can be one of this part."""
        if self.is_centered:
            return is_centered(line, PAGE_MIDDLE, self.size)
        return starts_at(line, TEXT_LEFT, self.size)


PAYABLE = "amount to pay"
LEGAL_LINE = 4.95
PARTS = MappingProxyType(
    {
        "footnote": Part(FOOTNOTE, is_centered=False, line_distance=0, distances={PAYABLE: 13.9}),
        "notice": Part(
            NOTICE,
            is_centered=True,
            line_distance=9,
            distances={PAYABLE: 13.4, "footnote": 11.5},
        ),
        "legal_notes": Part(
            LEGAL,
            is_centered=False,
            line_distance=LEGAL_LINE,
            distances={PAYABLE: 14.7, "footnote": 12.5, "notice": 12.9},
        ),
    }
)


def find_notes(payable: Text, lines: Lines, pages: Sequence[Text]) -> Notes:
    """Finds the parts in the lines below the amount to pay, of which some can be on the next page."""
    flow = TextFlow.between(pages, MARGINS)
    above, last = PAYABLE, payable
    parts: dict[str, Sequence[Text]] = {}
    rest = lines
    for name, part in PARTS.items():
        block = _find_block(rest, part)
        if block and _can_follow(last, block, part.distances[above], flow):
            parts[name] = block
            rest = rest[len(block) :]
            above, last = name, block[-1]
    return parts


def _can_follow(last: Text, block: Sequence[Text], distance: float, flow: TextFlow) -> bool:
    if block[0].page == last.page:
        return follows(last, block[0], distance)
    return flow.can_start(last, block, distance)


def _find_block(lines: Sequence[Text], part: Part) -> Sequence[Text]:
    """Takes the lines at the start that belong to a part. Only the notice and the legal lines can have several."""
    own = list(takewhile(part.has, lines))
    return take_run(own, part.line_distance) if part.line_distance else own[:1]


def read_notes(claims: Claims, notes: Notes) -> None:
    """Reads the parts. An unknown footnote and a notice can say anything about the worth of the document."""
    document = claims.document
    for line in notes.get("footnote", ()):
        document.data.read("footnote", line)
        if not FOOTNOTE_LABEL.is_known(line.text):
            message = f'"{line.text}" is not a known sentence. It may change what the document is worth.'
            document.warn("unknown_message", message, line)
    notice = notes.get("notice", ())
    document.data.read("notice", *notice)
    STATUS.warn_about_sentences(document, notice)
    legal = notes.get("legal_notes", ())
    document.variable_text("legal_notes", *legal)
    STATUS.warn_about_prose(document, legal)
