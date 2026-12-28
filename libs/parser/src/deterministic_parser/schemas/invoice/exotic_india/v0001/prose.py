"""Finds the greeting and the message below the title."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import WIDTH, is_wrapped

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import Frame, Start

# From the top of one line to the top of the next.
LINE = 15
TITLE_TO_GREETING = (46.4, 47.9)
# The place of a missing greeting stays empty.
TITLE_TO_MESSAGE = (71.9, 73.4)
GREETING_TO_MESSAGE = 25.5
MESSAGE_TO_NUMBER = 51.9


class Prose(NamedTuple):
    """The lines of both texts; one that is not there, or not at its place, is empty."""

    greeting: Sequence[Text] = ()
    message: Sequence[Text] = ()


def find_prose(start: Start, lines: Sequence[Text], number: Text) -> Prose:
    """Finds the texts between the title and the number of the invoice."""
    frame = start.frame
    if not lines or not all(map(frame.is_prose, lines)):
        return Prose()
    if not frame.is_at(lines[-1], number, MESSAGE_TO_NUMBER):
        return Prose()
    paragraphs = _split_paragraphs(frame, lines)
    message = paragraphs.pop()
    if not paragraphs:
        is_message = frame.is_at(start.title, message[0], *TITLE_TO_MESSAGE)
        return Prose(message=message if is_message else ())
    greeting = paragraphs.pop()
    is_greeting = frame.is_at(start.title, greeting[0], *TITLE_TO_GREETING)
    is_near = frame.is_at(greeting[-1], message[0], GREETING_TO_MESSAGE)
    is_certain = is_greeting and is_near and not paragraphs
    return Prose(greeting, message) if is_certain else Prose()


def _split_paragraphs(frame: Frame, lines: Sequence[Text]) -> list[list[Text]]:
    paragraphs = [[lines[0]]]
    for before, line in pairwise(lines):
        is_next = frame.is_at(before, line, LINE)
        if is_next and is_wrapped(frame, before, line, WIDTH):
            paragraphs[-1].append(line)
        else:
            paragraphs.append([line])
    return paragraphs
