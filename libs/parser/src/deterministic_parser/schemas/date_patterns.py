"""Takes the patterns apart with which a language writes dates, and texts in the same way."""

import re
from functools import cache
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.date_languages import load_languages, simplify_date

if TYPE_CHECKING:
    from collections.abc import Collection, Iterator, Sequence

MARCH = 3
# From this width on, a pattern has the name of the month and not its number.
NAME_WIDTH = 3
# Letters that no text has. They stand for the parts of a date.
YEAR = "\ue000"
MONTH = "\ue001"
DAY = "\ue002"
WEEKDAY = "\ue003"
MARKS = re.compile("([\ue000-\ue003])")
UNKNOWN_PART = "\ue004"
# The letters of the patterns, two of which have a second form, and those of the orders.
FIELDS = str.maketrans("yMLdEc", "\ue000\ue001\ue001\ue002\ue003\ue003")
# A quoted text or a letter that is repeated for its form. Everything else stands for itself.
PATTERN_PART = re.compile(r"'([^']*)'|([A-Za-z])\2*")
NUMBER = re.compile(r"\d+")


class Forms(NamedTuple):
    """What a language writes before, between and behind the parts of a date."""

    starts: set[str]
    # Together with the marks on both sides, because in Japanese the word behind a day is also the short name of Sunday.
    separators: set[str]
    ends: set[str]


class Shape(NamedTuple):
    """A text with marks in the places of all parts of the date, taken apart."""

    start: str
    marks: Sequence[str]
    # What is behind each mark.
    texts: Sequence[str]

    def list_separators(self) -> Iterator[str]:
        """Puts what is between two marks together with them."""
        neighbours = pairwise(self.marks)
        for (before, after), text in zip(neighbours, self.texts, strict=False):
            yield f"{before}{text}{after}"


def split_shape(shape: str) -> Shape:
    """Splits a text at its marks."""
    start, *rest = MARKS.split(shape)
    return Shape(start, rest[::2], rest[1::2])


@cache
def list_forms(code: str) -> Forms:
    """Takes the patterns of a language apart. One with other parts, such as an era, is left out."""
    language = load_languages()[code]
    forms = Forms({""}, set(), {""})
    # Some patterns have the number of the month and a word beside it, which together are its name.
    names = [name.text for name in language.months if name.number == MARCH]
    numbered = list(filter(NUMBER.search, names))
    for pattern in language.patterns:
        shape = _draw_shape(pattern, numbered)
        if all(mark in shape.marks for mark in (YEAR, MONTH, DAY)):
            forms.starts.add(shape.start)
            forms.separators.update(shape.list_separators())
            forms.ends.add(shape.texts[-1])
    return forms


def _draw_shape(pattern: str, march: Collection[str]) -> Shape:
    """Puts marks in the places of the parts of a pattern, or returns nothing if it has others."""
    # Two apostrophes stand for one that is printed.
    drawn = PATTERN_PART.sub(_draw_part, pattern.replace("''", "\N{RIGHT SINGLE QUOTATION MARK}"))
    if UNKNOWN_PART in drawn:
        return split_shape("")
    shape = simplify_date(drawn)
    for name in march:
        shape = shape.replace(name, MONTH)
    return split_shape(shape)


def _draw_part(match: re.Match[str]) -> str:
    quoted, letter = match.groups()
    if letter is None:
        return str(quoted)
    mark = letter.translate(FIELDS)
    if mark == MONTH and len(match.group()) < NAME_WIDTH:
        return str(MARCH)
    return UNKNOWN_PART if mark == letter else mark
