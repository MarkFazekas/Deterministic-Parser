"""Checks for every schema that it joins no texts over a page break where the page before had room for more.

It needs no code for a new schema. In each case with several pages, a page is opened where a text goes on at the next
one: what is below that text moves down, or the text on the next page does. Then it is not certain any more that the
two belong together, so the schema must not join them.
"""

from array import array
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise
from operator import add
from typing import TYPE_CHECKING, NamedTuple

import pytest
from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Complete
from deterministic_parser.document import Fields
from deterministic_parser.engine import read_pdf
from deterministic_parser.extraction import ExtractedDocument, extract
from test_cases import CASES, PDFS, name_case

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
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
# In points; more than any text that is kept together needs.
SPACE = 700


class Reading(NamedTuple):
    """The result of a parse, and the texts that the schemas have joined over page breaks."""

    answer: ParseResult
    joined: Joined


@pytest.fixture
def read(monkeypatch: pytest.MonkeyPatch) -> Read:
    read_field = Fields.read
    joined: defaultdict[int, Pairs] = defaultdict(list)

    def watch(fields: Fields, name: str, *parts: Text | None, **options: object) -> object:  # noqa: WPS430 -- it needs the list
        answer = read_field(fields, name, *parts, **options)
        for before, after in pairwise(filter(None, parts)):
            if answer is not None and before.page != after.page:
                joined[before.page].append((before, after))
        return answer

    def run(document: ExtractedDocument) -> Reading:  # noqa: WPS430 -- it needs the list
        joined.clear()
        monkeypatch.setattr("deterministic_parser.engine.extract", lambda *_: document)
        answer = read_pdf(b"", SHIPPED_LIBRARY, DEFAULT_LIMITS)
        return Reading(answer, dict(joined))

    monkeypatch.setattr(Fields, "read", watch)
    return run


def open_page(document: ExtractedDocument, number: int, edge: float) -> ExtractedDocument:
    """Moves everything down that starts below an edge, and makes the page higher."""
    pages = list(document.pages)
    changed = _move_down(pages[number - 1], edge)
    pages[number - 1] = changed
    return replace(document, pages=tuple(pages))


def _move_down(page: ExtractedPage, edge: float) -> ExtractedPage:
    characters = page.characters
    distances = [SPACE if top > edge else 0 for top in characters.top]
    moved = {}
    for name in ("top", "bottom", "baseline"):
        places = getattr(characters, name)
        sums = map(add, places, distances, strict=True)
        moved[name] = array("d", sums)
    height = page.height + SPACE
    return replace(page, height=height, characters=replace(characters, **moved))


def list_changes(document: ExtractedDocument, joined: Joined) -> Iterator[tuple[int, ExtractedDocument]]:
    """Opens each page break at which texts are joined: above it, and below it."""
    for number, pairs in joined.items():
        end = max(before.top for before, _ in pairs)
        start = min(after.top for _, after in pairs)
        # A line and small print beside it do not have exactly the same top.
        yield number, open_page(document, number, end + 1)
        yield number, open_page(document, number + 1, start - 1)


@pytest.mark.parametrize("path", SHIPPED, ids=name_case)
def test_text_does_not_go_on_after_a_page_with_room(path: Path, read: Read) -> None:
    document = extract(path.read_bytes(), DEFAULT_LIMITS.max_pages)
    for number, changed in list_changes(document, read(document).joined):
        answer, joined = read(changed)
        assert number not in joined
        assert not isinstance(answer, Complete)
