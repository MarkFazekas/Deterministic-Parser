"""Checks for every schema that a page that is missing, there twice or at another place is noticed.

It needs no code for a new schema or a new case. Each case with several pages is read again without each of its pages,
with each page twice, and with each two neighbours in the other order. The result must be incomplete, or have a warning
that the case itself does not have. What no page shows is listed with its reason. A case that is already incomplete is
not checked, because its changes are incomplete too.
"""

from dataclasses import replace
from itertools import count
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Complete, UnknownLayout, parse_pdf
from deterministic_parser.engine import read_pdf
from deterministic_parser.extraction import ExtractedDocument, extract
from deterministic_parser.extraction.pdfium import SecondOpinion
from deterministic_parser.result import ParseWarning
from made_pdfs import draw_lines, make_pdf
from test_cases import CASES, PDFS

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
    from pathlib import Path

    from deterministic_parser import ParseResult
    from deterministic_parser.extraction import ExtractedPage

    Read = Callable[[ExtractedDocument], ParseResult]
    # The numbers of the pages that a change leaves.
    Order = tuple[int, ...]

FOLDER = CASES / "shipped"
SHIPPED = tuple(path for path in PDFS if path.is_relative_to(FOLDER))

# The reasons why nothing on the other pages shows the change. Each of them is in the guide too.
OPTIONAL_END = "The last page has only optional parts, such as terms or contacts, and nothing before it announces them."
FREE_TEXT = "The page has only lines of one free text, which goes on at the next page."
SAME_SUMS = "The two pages have only whole items, which add up to the same sum in any order."
# The same for Transaction Details, whose cases also have pages without these parts.
OPTIONAL_IN_CASES = "The parts of the last page are optional in the cases, although all originals so far have them."
# These warnings of the engine only say on which pages something is.
PAGE_WARNINGS = frozenset(("identified_letters", "invisible_text", "repeated_text"))
# By the case and the change, such as "without 2" or "2 and 3 swapped".
UNNOTICED: Mapping[str, Mapping[str, str]] = MappingProxyType(
    {
        "invoice/exotic-india/0001/several-pages": {"2 and 3 swapped": SAME_SUMS},
        "invoice/purchase-confirmed/0001/several-pages": {"without 2": FREE_TEXT},
        "invoice/teachable/0001/several-pages": {"without 2": FREE_TEXT},
        "invoice/terms-and-notes/0001/several-pages": {"without 5": OPTIONAL_END, "2 and 3 swapped": SAME_SUMS},
        "invoice/transaction-details/0001/every-field": {"without 2": OPTIONAL_IN_CASES},
        "invoice/transaction-details/0002/cad-contact-on-second-page": {"without 2": OPTIONAL_IN_CASES},
        "invoice/wise-classic/0001/labels-in-texts-sek": {"without 2": OPTIONAL_END},
        "invoice/wise-classic/0001/long-words": {"without 6": OPTIONAL_END},
        "invoice/wise-classic/0001/several-pages": {"2 and 3 swapped": SAME_SUMS},
        "invoice/wise-web/0001/several-pages": {"without 4": OPTIONAL_END},
        "invoice/wise-web/0001/several-pages-arial": {"without 4": OPTIONAL_END},
        "invoice/woocommerce/0001/footer-on-new-page": {"without 2": OPTIONAL_END},
    }
)


@pytest.fixture
def read(monkeypatch: pytest.MonkeyPatch) -> Read:
    def run(document: ExtractedDocument) -> ParseResult:  # noqa: WPS430 -- it needs the fixture
        monkeypatch.setattr("deterministic_parser.engine.extract", lambda *_: document)
        return read_pdf(b"", SHIPPED_LIBRARY, DEFAULT_LIMITS)

    return run


def name_shipped(path: Path) -> str:
    return str(path.parent.relative_to(FOLDER))


def renumber(number: int, page: ExtractedPage) -> ExtractedPage:
    return replace(page, number=number)


def arrange(document: ExtractedDocument, order: Order) -> ExtractedDocument:
    """Puts pages together, by their numbers from 1 on. They get new numbers, as those of a real file."""
    chosen = [document.pages[number - 1] for number in order]
    pages = tuple(map(renumber, count(1), chosen, strict=False))
    return replace(document, pages=pages)


def list_orders(page_count: int) -> Iterator[tuple[str, Order]]:
    """Names each change of a document with this many pages."""
    numbers = tuple(range(1, page_count + 1))
    for place, number in enumerate(numbers):
        before, after = numbers[:place], numbers[number:]
        yield f"without {number}", before + after
        yield f"{number} twice", (*before, number, number, *after)
        if after:
            following, *others = after
            swapped = (following, number, *others)
            yield f"{number} and {following} swapped", before + swapped


def list_warnings(answer: ParseResult) -> set[tuple[str, str]]:
    """Lists the warnings that can tell of a change; the others repeat the numbers of the pages, which it moves."""
    telling = [warning for warning in answer.warnings if warning.code not in PAGE_WARNINGS]
    return {(warning.code, warning.message) for warning in telling}


def find_unnoticed(document: ExtractedDocument, read: Read) -> set[str]:
    """Returns the names of the changes after which the result looks as good as before."""
    complete = {}
    for change, order in list_orders(len(document.pages)):
        answer = read(arrange(document, order))
        if isinstance(answer, Complete):
            complete[change] = list_warnings(answer)
    if not complete:
        return set()
    usual = list_warnings(read(document))
    return {name for name, warnings in complete.items() if warnings <= usual}


@pytest.mark.parametrize("path", SHIPPED, ids=name_shipped)
def test_changed_pages_are_noticed(path: Path, read: Read) -> None:
    pdf = path.read_bytes()
    unnoticed = set()
    # Counting the pages is much faster than reading them.
    if SecondOpinion(pdf).page_count > 1:
        document = extract(pdf, DEFAULT_LIMITS.max_pages)
        unnoticed = find_unnoticed(document, read)

    expected = UNNOTICED.get(name_shipped(path), {})
    assert unnoticed == set(expected)


def test_exceptions_are_cases() -> None:
    assert set(map(name_shipped, SHIPPED)) >= UNNOTICED.keys()


def test_page_that_is_there_twice_is_a_warning() -> None:
    first, second = draw_lines("One"), draw_lines("Two")
    answer = parse_pdf(make_pdf(first, second, first), SHIPPED_LIBRARY)

    warning = only(answer.warnings)
    assert (warning.code, warning.page) == ("repeated_page", 3)


def test_page_twice_after_a_similar_one_is_a_warning() -> None:
    moved = draw_lines("One", left=60)
    answer = parse_pdf(make_pdf(draw_lines("One"), moved, moved), SHIPPED_LIBRARY)

    warning = only(answer.warnings)
    assert (warning.code, warning.page) == ("repeated_page", 3)
    assert warning.message.endswith("as page 2.")


@pytest.mark.parametrize(
    ("code", "is_listed"),
    [("identified_letters", False), ("invisible_text", False), ("repeated_text", False), ("repeated_page", True)],
)
def test_warning_that_only_names_pages_is_not_listed(code: str, *, is_listed: bool) -> None:
    answer = UnknownLayout(warnings=(ParseWarning(code=code, message="Pages: 1, 2."),))

    assert bool(list_warnings(answer)) == is_listed


def test_similar_pages_are_no_warning() -> None:
    moved = draw_lines("One", left=60)
    answer = parse_pdf(make_pdf(draw_lines("One"), moved, b"", b""), SHIPPED_LIBRARY)

    assert not answer.warnings
