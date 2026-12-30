"""Reads the comment below the total, which can go on on the next pages."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import LEFT, LINE, follows, is_text_from
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import CLEAR_LABELS, STATUS
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.footer import Page
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.top import Top
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.totals import Totals

# From the top of one line to the top of the next: between two paragraphs, and with an empty one between them.
PARAGRAPH = 14.8
EMPTY_PARAGRAPH = 29.6
AFTER_TOTAL = 25.9
AFTER_SENTENCE = 19.5
# Above the footer.
SPACE_BELOW = 9.8

# None of the clear labels is an amount, so a sentence can have each of them.
USUAL = Usual(in_sentences=CLEAR_LABELS)


def read_comment(reader: Reader, totals: Totals, flow: TextFlow) -> None:
    """Reads the lines as long as each follows the one before, on the same page or at the top of the next one."""
    above = totals.sentence or totals.amount
    distances: Sequence[float] = (AFTER_SENTENCE if totals.sentence else AFTER_TOTAL,)
    lines: list[Text] = []
    for line in totals.comment:
        is_below = follows(above, line, *distances)
        is_next = is_below or flow.goes_on(above, line, max(distances))
        if not (is_next and is_text_from(line, LEFT)):
            break
        lines.append(line)
        above, distances = line, (LINE, PARAGRAPH, EMPTY_PARAGRAPH)
    if read_free_text(reader.document, "comment", lines, clear=(), usual=USUAL):
        STATUS.warn_about_sentences(reader.document, lines)


def measure_bodies(pages: Sequence[Page], tops: Mapping[int, Top]) -> TextFlow:
    """Measures the space for the text on each page, which is between the parts that every page repeats."""
    bodies = {}
    for number, page in enumerate(pages, start=1):
        top = tops.get(number)
        if top:
            bodies[number] = Body(top.body_start, page.end - SPACE_BELOW)
    return TextFlow(bodies)
