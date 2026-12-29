"""Knows the names of the months and weekdays of each language, and its patterns for dates, from the data of Babel.

Import it only when it is needed, because loading it takes time. Only the plain data is read, because the functions of
Babel for dates look up the language and the time zone of the machine.
"""

import pickle
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, override
from unicodedata import category, normalize

from babel import localedata
from babel.core import get_global

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

# These call the months of another calendar by the same names, so nobody can tell which day is meant.
OTHER_CALENDARS = frozenset(
    (
        # Ethiopia and Eritrea: their own calendar has the same names, and its year is seven or eight less.
        *("aa", "byn", "gez", "om", "ssy", "ti"),
        # Tibet and Bhutan count the months of the moon in the same words. The last language names them after full moons.
        *("bo", "dz", "si"),
        # Church Slavonic is the language of churches that use the Julian calendar, which is 13 days behind.
        "cu",
    )
)
# The number of a month in another calendar. The name still counts, as another meaning of the same word.
NO_MONTH = 0
ROOT = "root"
FULL = "wide"
ABBREVIATED = "abbreviated"
# The letters and signs that differ only in some programs, or in upper case, where a Turkish "i" has a dot or none.
ALIKE = str.maketrans("\N{LATIN SMALL LETTER DOTLESS I}\N{RIGHT SINGLE QUOTATION MARK}", "i'")
DOTTED_I = "i\N{COMBINING DOT ABOVE}"


class Name(NamedTuple):
    """The name of a month or a weekday: 1 is January, and 0 is Monday."""

    text: str
    number: int
    # An abbreviation is not enough to know the month, because other programs shorten the names in other ways.
    is_full: bool


class _StoredObject:
    """Stands for an object of Babel in its data, and keeps what is stored of it."""

    def __setstate__(self, state: Any) -> None:  # noqa: ANN401 -- the data has no types
        self.state = state


class _DataReader(pickle.Unpickler):
    """Reads the data without the modules of Babel to which its objects belong."""

    @override
    def find_class(self, module_name: str, global_name: str, /) -> type[_StoredObject]:
        return _StoredObject


class Language(NamedTuple):
    """What a language has, in all its scripts and countries together."""

    months: set[Name]
    weekdays: set[Name]
    patterns: set[str]


@cache
def load_languages() -> Mapping[str, Language]:
    """Loads all languages by their codes. They are the same on every machine."""
    languages: dict[str, Language] = {}
    for identifier in sorted(localedata.locale_identifiers()):
        stored = _load_data(identifier)
        code = _find_code(identifier)
        empty = Language(set(), set(), set())
        language = languages.setdefault(code, empty)
        language.months.update(_list_months(code, stored))
        for width in (FULL, ABBREVIATED):
            weekdays = _list_names(stored, "days", width)
            language.weekdays.update(weekdays)
        language.patterns.update(_list_patterns(stored))
    return languages


def simplify_date(text: str) -> str:
    """Leaves out what does not count: upper and lower case, equal forms of a letter, and signs that nobody sees."""
    if text.isascii():
        return text.casefold()
    plain = "".join(map(_simplify_letter, text)).casefold()
    decomposed = normalize("NFD", plain)
    return decomposed.translate(ALIKE).replace(DOTTED_I, "i")


def _simplify_letter(letter: str) -> str:
    kind = category(letter)
    if kind == "Cf":
        return ""
    # A raised 2 is no part of a number, so it must not become a normal digit.
    return letter if kind == "No" else normalize("NFKD", letter)


def _load_data(identifier: str) -> Mapping[str, Any]:
    path = localedata.resolve_locale_filename(identifier)
    with Path(path).open("rb") as data_file:
        stored: Mapping[str, Any] = _DataReader(data_file).load()
    return stored


def _find_code(identifier: str) -> str:
    """Finds the language of a country or script. Both kinds of Norwegian have the months of their parent."""
    parent = get_global("parent_exceptions").get(identifier, ROOT)
    name = identifier if parent == ROOT else parent
    return name.partition("_")[0]


def _list_months(code: str, stored: Mapping[str, Any]) -> Iterator[Name]:
    for width in (FULL, ABBREVIATED):
        for name in _list_names(stored, "months", width):
            yield name._replace(number=NO_MONTH) if code in OTHER_CALENDARS else name


def _list_names(stored: Mapping[str, Any], kind: str, width: str) -> Iterator[Name]:
    """Lists the names; some languages have one form in a date and another one alone."""
    contexts = _find_part(stored, kind)
    for context in ("format", "stand-alone"):
        widths = _find_part(contexts, context)
        for number, printed in _find_part(widths, width).items():
            text = simplify_date(printed).strip()
            yield Name(text.removesuffix("."), number, width == FULL)


def _find_part(stored: Mapping[Any, Any], key: str) -> Mapping[Any, Any]:
    """Returns a part of the data, or nothing if it is missing or only refers to another part."""
    part = stored.get(key)
    return part if isinstance(part, dict) else {}


def _list_patterns(stored: Mapping[str, Any]) -> Iterator[str]:
    for kind in ("date_formats", "datetime_skeletons"):
        for form in _find_part(stored, kind).values():
            yield form.state["pattern"]
