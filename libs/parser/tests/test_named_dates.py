"""Tests of dates with the name of a month in any language, in a document that has nothing else.

One document has many dates, because loading the languages takes half a second. The fourth of March 2031 is a Tuesday.
"""

import hashlib
from datetime import date
from typing import TYPE_CHECKING

import pytest
from babel import Locale, localedata
from babel.dates import format_date
from deterministic_parser.schemas.date_languages import load_languages
from made_diaries import read_days

if TYPE_CHECKING:
    from collections.abc import Sequence

TUESDAY = date(2031, 3, 4)
MAY = date(2031, 5, 4)
NOVEMBER = date(2031, 11, 4)

# spell-checker:disable -- the dates are in many languages
SAMPLES = (
    # The orders, and words between the parts.
    "4 mars 2031",
    "4. March 2031",
    "March 4, 2031",
    "4 de marzo de 2031",
    "2031 m. kovo 4 d.",
    "2031. gada 4. marts",
    "2031(e)ko martxoaren 4(a)",
    # The form of a month in a date, and the one that stands alone.
    "4 marca 2031",
    "4 marzec 2031",
    "4. maaliskuuta 2031",
    # Other scripts and digits.
    "4 марта 2031",
    "4 Μαρτίου 2031",
    "4 มีนาคม 2031",
    "2031年3月4日",
    "2031년 3월 4일",
    "४ मार्च २०३१",
    # The weekday, before and behind the date.
    "mardi 4 mars 2031",
    "Tuesday, March 4, 2031",
    "2031년 3월 4일 화요일",
    "2031 m. kovo 4 d., antradienis",
    # An abbreviation with a weekday, with a point and without.
    "mar. 4 févr. 2031",
    "mardi 4 févr 2031",
    # Capital letters, two of which only Turkish has, and an accent that is a letter of its own.
    "4 MARS 2031",
    "4 NİSAN 2031",
    "4 KASIM 2031",
    "4 de\N{NO-BREAK SPACE}MARÇO de 2031",
    "4 fe\N{COMBINING ACUTE ACCENT}vrier 2031",
)
FEBRUARY = ("févr", "fe\N{COMBINING ACUTE ACCENT}vrier")

UNCLEAR = (
    # The weekday is wrong, or the date does not exist.
    "mercredi 4 mars 2031",
    "31 avril 2031",
    "0 mars 2031",
    # A word that is no month, or that no language has between the parts.
    "4 mardi 2031",
    "4 marrs 2031",
    "4 mars avant 2031",
    "4 mars 2031 payé",
    "le 4 mars 2031",
    # Words of two languages.
    "4 de março 2031 d.",
    "Tuesday 4 mars 2031",
    # Other numbers.
    "4 mars 31",
    "4 mars 20311",
    "004 mars 2031",
    "4 5 mars 2031",
    "4\N{SUPERSCRIPT TWO} mars 2031",
    "४ mars 2031",
    "4/mars/2031",
    "4 -mars 2031",
    # The year of another calendar, and the months of others.
    "4 มีนาคม 2574",
    "4 መጋቢት 2023",
    "4 Bitootessa 2023",
    # In another language, each of these is another month.
    "4 listopad 2031",
    "4 out 2031",
    # A letter that has no meaning.
    "\ue000 4 mars",
    "\ue0004 mars 2031",
    # Alone, an abbreviation is never clear. Other programs write the first two in French and Albanian for July.
    "4 jui 2031",
    "4 kor 2031",
    "4 févr. 2031",
    "4 sep. 2031",
    # The weekday is wrong, or an abbreviation begins the names of two months in the language of the weekday.
    "mercredi 4 févr. 2031",
    "mercredi 4 jui 2031",
    "vendredi 4 jui 2031",
    "4 de 2031",
)


def find_month(printed: str) -> int:
    """Finds the month of a sample, which is March for most of them."""
    if any(name in printed for name in FEBRUARY):
        return 2
    others = {"4 NİSAN 2031": 4, "4 KASIM 2031": 11}
    return others.get(printed, 3)


def test_date_is_read_in_any_language() -> None:
    expected = [TUESDAY.replace(month=month) for month in map(find_month, SAMPLES)]

    assert read_days(*SAMPLES) == expected


def test_unclear_date_is_a_leftover() -> None:
    assert set(read_days(*UNCLEAR)) == {None}


def test_words_of_the_date_decide_the_language() -> None:
    days = read_days("wtorek, 4 listopad 2031", "subota, 4. listopad 2031.", "dimanche 4 mai 2031", "4 mai 2031")

    assert days == [NOVEMBER, date(2031, 10, 4), MAY, None]


@pytest.mark.parametrize(
    ("other", "days"),
    [
        ("środa, 5 listopad 2031", [NOVEMBER, None]),
        ("srijeda, 5. studenoga 2031.", [date(2031, 10, 4), None]),
        ("dimanche 4 mai 2031", [None, MAY]),
        # It has a wrong weekday, or is no date.
        ("piątek, 5 listopad 2031", [None, None]),
        ("listopad", [None, None]),
    ],
)
def test_other_date_decides_the_language(other: str, days: list[date | None]) -> None:
    assert read_days("4 listopad 2031", "4 mai 2031", f"Printed on {other}") == days


@pytest.mark.parametrize(
    ("printed", "other", "day"),
    [
        ("4 févr. 2031", "mardi 8 juillet 2031", date(2031, 2, 4)),
        ("4 févr. 2031", "8 juillet 2031", date(2031, 2, 4)),
        # Another abbreviation decides nothing without a weekday.
        ("4 févr. 2031", "8 juil. 2031", None),
        ("4 févr. 2031", "mardi 8 juil. 2031", date(2031, 2, 4)),
        ("4 févr. 2031", "8 lipca 2031", None),
        # Each begins the names of two months in the language of the other date.
        ("4 jui 2031", "mardi 8 juillet 2031", None),
        ("4 juu 2031", "teisipäev, 8. juuli 2031", None),
        # The data has only one of these for Albanian.
        ("4 kor 2031", "e martë, 8 korrik 2031", None),
        ("4 korr 2031", "e martë, 8 korrik 2031", date(2031, 7, 4)),
    ],
)
def test_abbreviation_needs_the_language(printed: str, other: str, day: date | None) -> None:
    assert read_days(printed, f"Printed on {other}") == [day]


@pytest.mark.parametrize(
    ("title", "days"),
    [
        ("Diary dMy", [TUESDAY, None, None, None]),
        ("Diary Mdy", [None, TUESDAY, None, None]),
        ("Diary yMd", [None, None, TUESDAY, None]),
        ("Diary ydM", [None, None, None, TUESDAY]),
        ("Diary dMy yMd", [TUESDAY, None, TUESDAY, None]),
    ],
)
def test_layout_states_the_order(title: str, days: list[date | None]) -> None:
    lines = ("mardi 4 mars 2031", "March 4, 2031", "2031 m. kovo 4 d.", "2031. gada 4. marts")

    assert read_days(*lines, title=title) == days


# spell-checker:enable


@pytest.mark.parametrize("month", [3, 5, 10])
def test_no_language_gives_another_date(month: int) -> None:
    day = date(2031, month, 4)
    printed = _print_in_all_languages(day)

    days = read_days(*printed)

    assert set(days) == {day, None}
    # The others have the months of another calendar, or a word that is another month elsewhere.
    assert days.count(day) > 0.85 * len(printed)


def test_library_has_the_same_names_as_before() -> None:
    languages = load_languages()
    digest = hashlib.sha256()
    for code in sorted(languages):
        months, weekdays, patterns = languages[code]
        parts = (code, sorted(months), sorted(weekdays), sorted(patterns))
        digest.update(repr(parts).encode())

    # After an update of Babel, look at what has changed, and search for other calendars, before you change these.
    assert len(languages) == 331
    assert digest.hexdigest()[:16] == "5e85091c57599750"


def test_language_of_the_machine_does_not_matter(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LANGUAGE", "LC_ALL", "LC_TIME", "LANG"):
        monkeypatch.setenv(name, "pl_PL.UTF-8")
    monkeypatch.setenv("TZ", "Nowhere/Unknown")

    # spell-checker:disable-next-line -- a date in several languages
    assert read_days("4 listopad 2031", "4 mars 2031") == [None, TUESDAY]


def _print_in_all_languages(day: date) -> Sequence[str]:
    names = filter(str.isalpha, localedata.locale_identifiers())
    locales = map(Locale.parse, names)
    printed = [format_date(day, "full", locale) for locale in locales]
    # Some languages have no names of months, and the font of the test has only letters of 16 bits.
    return sorted(filter(_has_simple_letters, printed))


def _has_simple_letters(text: str) -> bool:
    is_simple = max(text) < "\uffff"
    return is_simple and any(map(str.isalpha, text))
