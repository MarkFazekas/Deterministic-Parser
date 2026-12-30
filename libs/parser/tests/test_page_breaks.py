"""Checks for every schema that it joins no texts over a page break where the page before had room for more.

It needs no code for a new schema, but a case in which a text goes on at the next page. Those that have none are listed.
In each case with several pages, a page is opened where a text goes on at the next one: what is below that text moves
down, or the text on the next page does. Then it is not certain any more that the two belong together, so the schema
must not join them.
"""

from array import array
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise
from operator import add
from typing import TYPE_CHECKING, NamedTuple

import pytest
from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Complete
from deterministic_parser.document import Document, Fields
from deterministic_parser.engine import read_pdf
from deterministic_parser.extraction import ExtractedDocument, extract
from deterministic_parser.extraction.pdfium import SecondOpinion
from test_cases import CASES, PDFS, name_case

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping
    from pathlib import Path

    from deterministic_parser import ParseResult
    from deterministic_parser.extraction import ExtractedPage
    from deterministic_parser.text import Text

    Pairs = list[tuple[Text, Text]]
    # The last lines before a page break and the first ones after it, by the number of the page before it.
    Joined = Mapping[int, Pairs]
    Read = Callable[[ExtractedDocument], "Reading"]

FOLDER = CASES / "shipped"
SHIPPED = tuple(path for path in PDFS if path.is_relative_to(FOLDER))
# How far a page is opened, in lines. The notes of Digistore24 have no labels, and there can be more space between them.
LINE = 1.2
LINE_COUNTS = defaultdict(lambda: 4, {"digistore24": 8})
# These are on every page and are no text that goes on.
REPEATED = frozenset(("page_numbers", "browser_header", "browser_footer"))
# The schemas that join no text over pages in any case, so the check below says nothing about them. Add one only if its
# layout has no such text, or if a test of its own proves the same.
UNCHECKED = frozenset(
    (
        "alza",
        "billingo",
        "billsoft",
        "billzone",
        "card-payment",
        "dhl-duty",
        "elopage",
        "exotic-india",
        "innvoice",
        "libristo",
        "nav-online",
        "netfone",
        "postal-services",
        "rounded-table",
        "shift-network",
        "szamlazz-hu",
        "tensoft",
        "thrivecart",
        "transaction-details",
        "woocommerce",
        "yettel",
    )
)


class Reading(NamedTuple):
    """The result of a parse, and the texts that the schemas have joined over page breaks."""

    answer: ParseResult
    joined: Joined


def remember(joined: defaultdict[int, Pairs], parts: Iterable[Text | None]) -> None:
    for before, after in pairwise(filter(None, parts)):
        if before.page != after.page:
            joined[before.page].append((before, after))


@pytest.fixture
def read(monkeypatch: pytest.MonkeyPatch) -> Read:
    read_field, claim_text = Fields.read, Document.variable_text
    joined: defaultdict[int, Pairs] = defaultdict(list)

    def watch(  # noqa: WPS430 -- it needs the list
        fields: Fields,
        name: str,
        *parts: Text | None,
        **options: object,
    ) -> object:
        answer = read_field(fields, name, *parts, **options)
        if answer is not None:
            remember(joined, parts)
        return answer

    def watch_text(document: Document, name: str, *texts: Text | None) -> None:  # noqa: WPS430 -- it needs the list
        claim_text(document, name, *texts)
        remember(joined, () if name in REPEATED else texts)

    def run(document: ExtractedDocument) -> Reading:  # noqa: WPS430 -- it needs the list
        joined.clear()
        monkeypatch.setattr("deterministic_parser.engine.extract", lambda *_: document)
        answer = read_pdf(b"", SHIPPED_LIBRARY, DEFAULT_LIMITS)
        return Reading(answer, dict(joined))

    monkeypatch.setattr(Fields, "read", watch)
    monkeypatch.setattr(Document, "variable_text", watch_text)
    return run


def open_page(document: ExtractedDocument, number: int, edge: float, space: float) -> ExtractedDocument:
    """Moves everything down that starts below an edge, and makes the page higher."""
    pages = list(document.pages)
    changed = _move_down(pages[number - 1], edge, space)
    pages[number - 1] = changed
    return replace(document, pages=tuple(pages))


def _move_down(page: ExtractedPage, edge: float, space: float) -> ExtractedPage:
    characters = page.characters
    distances = [space if top > edge else 0 for top in characters.top]
    moved = {}
    for name in ("top", "bottom", "baseline"):
        places = getattr(characters, name)
        sums = map(add, places, distances, strict=True)
        moved[name] = array("d", sums)
    height = page.height + space
    return replace(page, height=height, characters=replace(characters, **moved))


def list_changes(
    document: ExtractedDocument, joined: Joined, line_count: int
) -> Iterator[tuple[int, ExtractedDocument]]:
    """Opens each page break at which texts are joined: above it, and below it."""
    for number, pairs in joined.items():
        last_lines, first_lines = zip(*pairs, strict=True)
        end = max(line.top for line in last_lines)
        start = min(line.top for line in first_lines)
        size = max(line.size for line in first_lines)
        space = line_count * LINE * size
        # A line and small print beside it do not have exactly the same top.
        with_room = open_page(document, number, end + 1, space)
        lower = open_page(document, number + 1, start - 1, space)
        yield number, with_room
        yield number, lower


def name_schema(path: Path) -> str:
    """Returns the name of the schema in the path of a case."""
    _, folder, *_ = path.relative_to(FOLDER).parts
    return folder


NAMES = frozenset(map(name_schema, SHIPPED))


def has_page_breaks(path: Path) -> bool:
    """Counts the pages, which is much faster than reading them."""
    return SecondOpinion(path.read_bytes()).page_count > 1


@pytest.mark.parametrize("path", SHIPPED, ids=name_case)
def test_text_does_not_go_on_after_a_page_with_room(path: Path, read: Read) -> None:
    if not has_page_breaks(path):
        return
    document = extract(path.read_bytes(), DEFAULT_LIMITS.max_pages)
    line_count = LINE_COUNTS[name_schema(path)]
    joined = read(document).joined
    # Otherwise the schema does not belong to the list any more.
    assert not (joined and name_schema(path) in UNCHECKED)
    for number, changed in list_changes(document, joined, line_count):
        answer, still_joined = read(changed)
        assert number not in still_joined
        assert not isinstance(answer, Complete)


def test_every_listed_schema_has_a_case() -> None:
    assert NAMES >= UNCHECKED


@pytest.mark.parametrize("name", sorted(NAMES - UNCHECKED))
def test_every_other_schema_is_checked(name: str, read: Read) -> None:
    """One case that joins texts is enough for a schema. Each has a test of its own, because reading all takes long."""
    cases = [path for path in SHIPPED if name_schema(path) == name]
    long = filter(has_page_breaks, cases)
    documents = (extract(path.read_bytes(), DEFAULT_LIMITS.max_pages) for path in long)

    assert any(read(document).joined for document in documents)
