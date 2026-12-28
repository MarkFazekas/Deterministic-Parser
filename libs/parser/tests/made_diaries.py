"""Makes lists of dates in any script, and reads them."""

from itertools import batched
from typing import TYPE_CHECKING, Any

from deterministic_parser import Complete, Incomplete, SchemaLibrary, parse_pdf
from made_pdfs import PAGE_HEIGHT, make_pdf, make_stream

if TYPE_CHECKING:
    from collections.abc import Iterable
    from datetime import date

# A font without a program, in which the code of each letter is its Unicode value.
LETTERS = (
    b"/CIDInit /ProcSet findresource begin begincmap /CMapName /Own def "
    b"1 begincodespacerange <0000> <FFFF> endcodespacerange 1 beginbfrange <0000> <FFFF> <0000> endbfrange endcmap end"
)
FONT = (
    b"/Font << /F1 << /Type /Font /Subtype /Type0 /BaseFont /Sample /Encoding /Identity-H "
    b"/DescendantFonts [1000 0 R] /ToUnicode 1001 0 R >> >>"
)
DESCENDANT = (
    b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Sample /DW 600 "
    b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> >>"
)
TINY_LIBRARY = SchemaLibrary("tiny_schemas")


def make_diary(*lines: str) -> bytes:
    """Draws lines below each other, in any script whose letters have 16 bits."""
    pages = [_draw_page(page) for page in batched(lines, 35, strict=False)]
    extra = {1000: DESCENDANT, 1001: make_stream(LETTERS)}
    return make_pdf(*pages, resources=FONT, extra=extra)


def read_days(*lines: str, title: str = "Diary") -> list[date | None]:
    """Reads the dates of a diary; those that stay leftovers are nothing."""
    answer = parse_pdf(make_diary(title, *lines), TINY_LIBRARY)
    if isinstance(answer, Complete):
        return [entry["day"] for entry in answer.data.model_dump()["entries"]]
    assert isinstance(answer, Incomplete), answer
    entries: Any = answer.data["entries"]
    return [entry.get("day") for entry in entries]


def _draw_page(lines: Iterable[str]) -> bytes:
    return b"".join(_draw_line(*line) for line in enumerate(lines))


def _draw_line(place: int, line: str) -> bytes:
    codes = line.encode("utf-16-be").hex().encode()
    return b"BT /F1 10 Tf 50 %d Td <%b> Tj ET " % (PAGE_HEIGHT - 100 - 20 * place, codes)
