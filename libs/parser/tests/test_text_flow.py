"""Tests of the parse operation: whether a text goes on at the next page, on paper of any size."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import Complete
from made_pdfs import draw_text, make_pdf

if TYPE_CHECKING:
    from collections.abc import Iterable

    from conftest import MakeLibrary

    Baselines = tuple[int, ...]

ASK = """
    from deterministic_parser.schemas.text_flow import Body, TextFlow
    pages = document.pages
    before = page.lines[0]
    footers = page.lines[1:]
    after = pages[-1]
    flow = TextFlow.between(pages, (50, 50), headers=after.lines[:-1], footers=footers)
    assert flow.goes_on(before, after.lines[-1], 12) is {expected}
    lines = [before, after.lines[-1]]
    assert flow.take_connected(lines, 12) == lines[:1 + {expected}]
    assert flow.take_connected([], 12) == []
    assert not TextFlow({{1: Body(50, 700)}}).goes_on(before, after, 12)
    document.data.read("text", *pages)
"""
# The paper ends 100 points higher.
SHORT_PAPER = b"/CropBox [0 100 595 842]"


def draw_at(baselines: Iterable[int]) -> bytes:
    return b"".join(draw_text(50, baseline, "Line") for baseline in baselines)


@pytest.mark.parametrize(
    ("before", "after", "page", "expected"),
    [
        # The text ends at 792, and at 692 on the shorter paper.
        ((785,), (60,), b"", True),
        # There is room for one line, which a browser leaves so that the last line does not stand alone.
        ((762,), (60,), b"", True),
        ((750,), (60,), b"", False),
        ((400,), (60,), b"", False),
        ((685,), (60,), SHORT_PAPER, True),
        ((650,), (60,), SHORT_PAPER, False),
        # The text on the next page does not start at its top.
        ((785,), (100,), b"", False),
        # It stands a little above the content of the page, or in the margin.
        ((785,), (55,), b"", True),
        ((785,), (45,), b"", False),
        ((785,), (20,), b"", False),
        # A header is repeated there.
        ((785,), (75, 100), b"", True),
        # Something is printed at the end of the page.
        ((650, 700), (60,), b"", False),
        ((672, 700), (60,), b"", True),
    ],
)
def test_text_goes_on_after_a_full_page(
    make_library: MakeLibrary,
    before: Baselines,
    after: Baselines,
    page: bytes,
    *,
    expected: bool,
) -> None:
    pdf = make_pdf(draw_at(before), draw_at(after), page=page)
    body = ASK.format(expected=expected)

    parse_as(Complete, pdf, make_library({"first": body}))


def test_text_does_not_skip_a_page(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_at([785]), b"", draw_at([60]))
    library = make_library({"first": ASK.format(expected=False)})

    parse_as(Complete, pdf, library)


@pytest.mark.parametrize(
    ("line_count", "expected"),
    [(1, False), (10, True)],
)
def test_block_kept_together_needs_its_whole_height(
    make_library: MakeLibrary, line_count: int, *, expected: bool
) -> None:
    end = 60 + 12 * line_count
    body = f"""
        from deterministic_parser.schemas.text_flow import TextFlow
        flow = TextFlow.between(document.pages, (50, 50))
        block = document.pages[1].lines
        assert flow.can_start(page, block, 12) is {expected}
        assert flow.can_start(block[0], block, 12)
        document.data.read("text", *document.pages)
    """
    block = draw_at(range(60, end, 12))
    pdf = make_pdf(draw_at([680]), block)
    library = make_library({"first": body})

    parse_as(Complete, pdf, library)


@pytest.mark.parametrize(
    ("rotation", "height"),
    [(0, 802), (90, 555), (180, 802), (270, 555)],
)
def test_height_is_that_of_the_visible_page(make_library: MakeLibrary, rotation: int, height: int) -> None:
    body = f"""
        assert page.page_height == page.within(top=2000).page_height == {height}
        document.data.read("text", page)
    """
    page = b"/CropBox [20 20 575 822] /Rotate %d" % rotation

    pdf = make_pdf(draw_at([400]), page=page)

    parse_as(Complete, pdf, make_library({"first": body}))
