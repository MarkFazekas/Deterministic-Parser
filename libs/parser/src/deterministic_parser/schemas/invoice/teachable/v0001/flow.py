"""Tells which lines belong together."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.spacing import SHORTEST_DISTANCE, measure_distance

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.teachable.v0001.frame import Frame

# All lengths are in units of the font size, and all distances are from the top of one line to that of the next.
# Between two lines of one text; the next text is at least 1.7 away.
LINE_DISTANCE = 1.35
# At least this lies between two parts of the receipt, which have a ruled line between them.
PART_DISTANCE = 2.9
WORD_GAP = 0.28
# The last lines that fit on a page are below this part of its width. The page is 1.41 times as high as it is wide.
PAGE_END = 1.31


def is_between(distance: float, limits: tuple[float, float]) -> bool:
    """Tells whether a distance is within two limits."""
    shortest, longest = limits
    return shortest <= distance <= longest


def is_next(frame: Frame, before: Text, after: Text) -> bool:
    """Tells whether two lines can be of one text. It goes on at the next page only if this one is full."""
    if before.page != after.page:
        return after.page == before.page + 1 and _is_at_the_end(frame, before)
    return is_between(measure_distance(before, after), (SHORTEST_DISTANCE, LINE_DISTANCE))


def _is_at_the_end(frame: Frame, line: Text) -> bool:
    """Tells whether a line is one of the last on a full page. The content is in the middle of the page."""
    page_width = frame.left + frame.right
    return line.bottom >= PAGE_END * page_width


def is_wrapped(frame: Frame, before: Text, after: Text, end: float) -> bool:
    """Tells whether a line can only be the rest of the one above, which had no space for the next word."""
    word = after.search(r"^\S+")
    if word is None or not is_next(frame, before, after):
        return False
    width = word.right - word.left
    return before.right + WORD_GAP * before.size + width > end


def is_broken(before: Text, after: Text, end: float) -> bool:
    """Tells whether a word can go on in the next line: the next letter had no space, or there is a hyphen."""
    letter = after.search(r"^\S")
    if letter is None:
        return False
    width = letter.right - letter.left
    return before.text.endswith("-") or before.right + width > end


def take_run(frame: Frame, lines: Iterable[Text]) -> list[Text]:
    """Takes the lines from the first one until the first gap."""
    run: list[Text] = []
    for line in lines:
        if run and not is_next(frame, run[-1], line):
            break
        run.append(line)
    return run


def count_breaks(frame: Frame, lines: Sequence[Text], end: float) -> int:
    """Counts the places where a new text certainly starts, because the line above had space for its first word."""
    pairs = pairwise(lines)
    breaks = [pair for pair in pairs if not is_wrapped(frame, *pair, end)]
    return len(breaks)


def find_first(lines: Sequence[Text], *labels: Label) -> int:
    """Returns the place of the first line that starts with one of the labels, or the number of lines."""
    for index, line in enumerate(lines):
        if starts_with(line, labels):
            return index
    return len(lines)


def starts_with(line: Text, labels: Iterable[Label]) -> bool:
    """Tells whether a line starts with one of the labels."""
    return any(find_start(line, label) for label in labels)


def find_start(line: Text, label: Label) -> Text | None:
    """Finds a label at the start of a line."""
    found = line.find_words(label)
    return found if found and found.left == line.left else None


def flatten(*texts: Text | str) -> str:
    """Joins texts without their gaps, so that they can be compared although their lines break at other places."""
    words = [word for text in texts for word in str(text).split()]
    return "".join(words)


def join(document: Document, lines: Sequence[Text]) -> Text | None:
    """Makes one text of lines on the same page."""
    pages = {line.page for line in lines}
    if len(pages) != 1:
        return None
    page = document.pages[min(pages) - 1]
    return page.pick(lines)
