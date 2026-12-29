"""Tests of the parse operation: a PDF to whose end a program has added a new version."""

from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import assert_unreadable, parse_as, read_text
from deterministic_parser import Complete, SchemaLibrary, UnreadableReason
from made_pdfs import draw_lines, make_pdf, update_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

FIRST = make_pdf(draw_lines("Total 5"))
CHANGED = update_pdf(FIRST, draw_lines("Total 7"))
# The place of the last table, and the lines around it.
BODY, _, END = CHANGED.rpartition(b"startxref\n")
PLACE = int(END.split()[0])
FRONT = b"x" * 100


@pytest.fixture
def library(make_library: MakeLibrary) -> SchemaLibrary:
    return make_library({"first": 'document.data.read("text", page)'})


def end_with(end: bytes) -> bytes:
    """Replaces the last lines of the changed file."""
    return BODY + end


DAMAGED = MappingProxyType(
    {
        "line before the place": end_with(b"startxref\nx\n%d\n%%%%EOF" % PLACE),
        "place on the same line": end_with(b"startxref %d\n%%%%EOF" % PLACE),
        "place in the table": end_with(b"startxref\n%d\n%%%%EOF" % (PLACE + 8)),
        "place behind the end": end_with(b"startxref\n%d\n%%%%EOF" % (2 * PLACE)),
        "without a place": end_with(b"startxref\n%%EOF"),
        "without the last lines": BODY,
        "cut off in the table": CHANGED[: PLACE + 8],
        "cut off behind the new object": CHANGED[: PLACE - 1],
        "cut off in the new object": CHANGED[: len(FIRST) + 60],
    }
)


@pytest.mark.parametrize("front", [b"", FRONT], ids=["", "bytes in front"])
@pytest.mark.parametrize("pdf", DAMAGED.values(), ids=DAMAGED)
def test_old_version_is_never_read(front: bytes, pdf: bytes) -> None:
    assert_unreadable(front + pdf, UnreadableReason.DAMAGED)


@pytest.mark.parametrize(
    ("pdf", "expected"),
    [
        (CHANGED, "Total 7"),
        (update_pdf(CHANGED, draw_lines("Total 9")), "Total 9"),
        (end_with(b"startxref\n%d\nx\n%%%%EOF" % PLACE), "Total 7"),
        (CHANGED + b"\n%%EOF\n", "Total 7"),
        (FIRST.replace(b"startxref\n", b"startxref "), "Total 5"),
        (FIRST[: FIRST.rindex(b"startxref")], "Total 5"),
    ],
    ids=[
        "changed",
        "changed twice",
        "line behind the place",
        "second end mark",
        "one version with a place on the same line",
        "one version that is cut off",
    ],
)
def test_last_version_is_read(library: SchemaLibrary, pdf: bytes, expected: str) -> None:
    assert read_text(parse_as(Complete, pdf, library)) == expected
