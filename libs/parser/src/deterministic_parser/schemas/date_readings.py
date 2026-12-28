"""Finds out what a date with the name of a month means, in each language that has its words."""

import re
from datetime import date
from functools import cache
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from babel.dates import tokenize_pattern

from deterministic_parser.schemas.date_languages import load_languages, simplify_date

if TYPE_CHECKING:
    from collections.abc import Collection, Iterator, Sequence

    from deterministic_parser.schemas.date_languages import Language, Name

# A year outside may be one of another calendar with the usual months, such as 2574 in Thailand.
FIRST_YEAR = 1900
LAST_YEAR = 2099
YEAR_DIGITS = 4
DAY_DIGITS = 2
MARCH = 3
# From this width on, a pattern has the name of the month and not its number.
NAME_WIDTH = 3
# Most languages have some of these, and a program writes them in the others too.
SEPARATORS = (" ", ", ", ". ", "., ")
# Letters that no text has. They stand for the parts of a date.
YEAR = "\ue000"
MONTH = "\ue001"
DAY = "\ue002"
WEEKDAY = "\ue003"
OTHER_PART = "\ue004"
MARKS = re.compile("([\ue000-\ue003])")
# The letters of the patterns, two of which have a second form, and those of the orders.
FIELDS = str.maketrans("yMLdEc", "\ue000\ue001\ue001\ue002\ue003\ue003")
ORDER_LETTERS = str.maketrans("\ue000\ue001\ue002", "yMd")
NUMBER = re.compile(r"\d+")


class Reading(NamedTuple):
    """What a text means in a language. There is no day if the date does not exist."""

    language: str
    day: date | None
    # The name of the month is clear, and the weekday is right.
    is_certain: bool


class _Forms(NamedTuple):
    """What a language writes before, between and behind the parts of a date."""

    starts: set[str]
    # Together with the marks on both sides, because in Japanese the word behind a day is also the short name of Sunday.
    separators: set[str]
    ends: set[str]


# A text with a mark in the place of a name, and the name.
type _Marked = tuple[str, Name]


class _Named(NamedTuple):
    """A text with marks in the places of the names."""

    shape: str
    month: Name
    weekday: Name | None


class _Shape(NamedTuple):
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


def find_date(text: str, orders: Collection[str], beside: str) -> date | None:
    """Finds the date that a text means, if it means the same in every language that has its words."""
    readings = list(_read(text, orders))
    others = {reading.language for reading in _read(beside, orders) if reading.is_certain}
    # If no language has both, the document has several, and the other date tells nothing.
    chosen = [reading for reading in readings if reading.language in others] or readings
    days = {reading.day for reading in chosen}
    is_certain = any(reading.is_certain for reading in chosen)
    return days.pop() if is_certain and len(days) == 1 else None


def _read(text: str, orders: Collection[str]) -> Iterator[Reading]:
    if MARKS.search(text):
        # A PDF may use these letters for its own signs.
        return
    plain = simplify_date(text)
    for code, language in load_languages().items():
        found = _find_names(plain, language)
        fitting = (named for named in found if _is_date(named.shape, orders, code))
        yield from (_make_reading(code, named) for named in fitting)


def _find_names(text: str, language: Language) -> Iterator[_Named]:
    """Lists each way in which a text can have the name of a month and, perhaps, of a weekday."""
    for with_month, month in _mark(text, language.months, MONTH):
        yield _Named(with_month, month, None)
        for shape, weekday in _mark(with_month, language.weekdays, WEEKDAY):
            yield _Named(shape, month, weekday)


def _mark(text: str, names: Collection[Name], mark: str) -> Iterator[_Marked]:
    """Puts a mark in the place of a name, once for each place of each name."""
    for name in names:
        before, *others = text.split(name.text)
        for place, behind in enumerate(others):
            rest = name.text.join(others[place:])
            yield f"{before}{mark}{rest}", name
            before = f"{before}{name.text}{behind}"


def _mark_number(match: re.Match[str]) -> str:
    size = len(match.group())
    if size == YEAR_DIGITS:
        return YEAR
    return DAY if size <= DAY_DIGITS else match.group()


def _split_shape(shape: str) -> _Shape:
    start, *rest = MARKS.split(shape)
    return _Shape(start, rest[::2], rest[1::2])


def _is_date(text: str, orders: Collection[str], code: str) -> bool:
    """Tells whether a text has each part of a date once, and nothing else but what the language writes."""
    marked = NUMBER.sub(_mark_number, text)
    shape = _split_shape(marked)
    marks = "".join(shape.marks)
    # The weekday stands before or behind the others.
    order = marks.removeprefix(WEEKDAY).removesuffix(WEEKDAY)
    if order.translate(ORDER_LETTERS) not in orders:
        return False
    return _has_own_words(shape, _list_forms(code))


def _has_own_words(shape: _Shape, forms: _Forms) -> bool:
    texts = map(_drop_point, shape.marks, shape.texts, strict=True)
    plain = shape._replace(texts=tuple(texts))
    separators = set(plain.list_separators())
    others = separators.difference(forms.separators)
    end = plain.texts[-1]
    if plain.start not in forms.starts or end not in forms.ends:
        return False
    unknown = {text[1:-1] for text in others}
    return unknown.issubset(SEPARATORS)


def _drop_point(mark: str, following: str) -> str:
    """Leaves out a point behind a name, which may be an abbreviation."""
    if mark in {MONTH, WEEKDAY} and following not in SEPARATORS:
        return following.removeprefix(".")
    return following


def _make_reading(code: str, named: _Named) -> Reading:
    day = _make_date(NUMBER.findall(named.shape), named.month.number)
    is_certain = named.month.is_clear
    if day and named.weekday:
        is_certain = is_certain and day.weekday() == named.weekday.number
    return Reading(code, day, is_certain)


def _make_date(numbers: Sequence[str], month: int) -> date | None:
    digits = "".join(numbers)
    zeros = {ord(digit) - int(digit) for digit in digits}
    day, year = map(int, sorted(numbers, key=len))
    is_usual = FIRST_YEAR <= year <= LAST_YEAR
    # Digits of two scripts are no date.
    if len(zeros) > 1 or not is_usual:
        return None
    try:
        return date(year, month, day)
    except ValueError:
        return None


@cache
def _list_forms(code: str) -> _Forms:
    """Takes the patterns of a language apart. One with other parts, such as an era, is left out."""
    language = load_languages()[code]
    forms = _Forms({""}, set(), {""})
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


def _draw_shape(pattern: str, march: Collection[str]) -> _Shape:
    """Puts marks in the places of the parts of a pattern."""
    parts = [_draw_part(part) for _, part in tokenize_pattern(pattern)]
    if OTHER_PART in parts:
        return _split_shape("")
    shape = simplify_date("".join(parts))
    for name in march:
        shape = shape.replace(name, MONTH)
    return _split_shape(shape)


def _draw_part(part: str | tuple[str, int]) -> str:
    if isinstance(part, str):
        return part
    letter, width = part
    mark = letter.translate(FIELDS)
    if mark == letter:
        return OTHER_PART
    return str(MARCH) if mark == MONTH and width < NAME_WIDTH else mark
