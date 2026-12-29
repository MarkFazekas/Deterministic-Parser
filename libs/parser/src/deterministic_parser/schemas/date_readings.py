"""Finds out what a date with the name of a month means, in each language that has its words."""

from datetime import date
from functools import cache
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.date_languages import load_languages, simplify_date
from deterministic_parser.schemas.date_patterns import DAY, MARKS, MONTH, NUMBER, WEEKDAY, YEAR, list_forms, split_shape

if TYPE_CHECKING:
    import re
    from collections.abc import Collection, Iterator, Sequence

    from deterministic_parser.schemas.date_languages import Language, Name
    from deterministic_parser.schemas.date_patterns import Forms, Shape

# A year outside may be one of another calendar with the usual months, such as 2574 in Thailand.
FIRST_YEAR = 1900
LAST_YEAR = 2099
YEAR_DIGITS = 4
DAY_DIGITS = 2
# The letters of the orders.
ORDER_LETTERS = str.maketrans("\ue000\ue001\ue002", "yMd")
# Most languages have some of these, and a program writes them in the others too.
SEPARATORS = (" ", ", ", ". ", "., ")


class Reading(NamedTuple):
    """What a text means in a language. There is no day if the date does not exist."""

    language: str
    day: date | None
    month: Name
    weekday: Name | None

    @property
    def is_right(self) -> bool:
        """Tells whether there is no weekday, or the right one."""
        if self.weekday is None or self.day is None:
            # A date that does not exist is refused anyway.
            return self.weekday is None
        return self.day.weekday() == self.weekday.number

    @property
    def tells_language(self) -> bool:
        """Tells whether there is a full name of a month, or a weekday."""
        return self.is_right and (self.month.is_full or self.weekday is not None)


# A text with a mark in the place of a name, and the name.
type _Marked = tuple[str, Name]


class _Named(NamedTuple):
    """A text with marks in the places of the names."""

    shape: str
    month: Name
    weekday: Name | None


def find_date(text: str, orders: tuple[str, ...], beside: str) -> date | None:
    """Finds the date that a text means, if it means the same in every language that has its words."""
    readings = _read(text, orders)
    others = {reading.language for reading in _read(beside, orders) if reading.tells_language}
    shared = [reading for reading in readings if reading.language in others]
    # If no language has both, the document has several, and the other date tells nothing.
    chosen = shared or readings
    days = {reading.day for reading in chosen}
    languages = others if shared else set()
    is_certain = any(_is_certain(reading, languages) for reading in chosen)
    return days.pop() if is_certain and len(days) == 1 else None


def _is_certain(reading: Reading, languages: Collection[str]) -> bool:
    """Tells whether a reading is enough to know the day. An abbreviation needs a weekday or the languages."""
    if reading.month.is_full or not reading.is_right:
        return reading.is_right
    possible = [
        language
        for code, language in load_languages().items()
        if code in languages or reading.weekday in language.weekdays
    ]
    # A program that shortens the names in another way may mean each month that begins like this.
    begun = {month for language in possible for month in _complete(reading.month.text, language)}
    return bool(possible) and begun.issubset({reading.month.number})


def _complete(abbreviation: str, language: Language) -> Iterator[int]:
    """Lists the months whose full names begin with an abbreviation."""
    for name in language.months:
        if name.is_full and name.text.startswith(abbreviation):
            yield name.number


@cache
def _read(text: str, orders: tuple[str, ...]) -> tuple[Reading, ...]:
    """Reads a text in each language that has its words. A long table repeats its dates, so the answer is kept."""
    return tuple(_list_readings(text, orders))


def _list_readings(text: str, orders: Collection[str]) -> Iterator[Reading]:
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
    # Looking first is much faster, because almost all names are missing.
    present = [name for name in names if name.text in text]
    for name in present:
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


def _is_date(text: str, orders: Collection[str], code: str) -> bool:
    """Tells whether a text has each part of a date once, and nothing else but what the language writes."""
    marked = NUMBER.sub(_mark_number, text)
    shape = split_shape(marked)
    marks = "".join(shape.marks)
    # The weekday stands before or behind the others.
    order = marks.removeprefix(WEEKDAY).removesuffix(WEEKDAY)
    if order.translate(ORDER_LETTERS) not in orders:
        return False
    return _has_own_words(shape, list_forms(code))


def _has_own_words(shape: Shape, forms: Forms) -> bool:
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
    return Reading(code, day, named.month, named.weekday)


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
