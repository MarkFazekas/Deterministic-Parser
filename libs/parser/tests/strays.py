"""Finds the places at which a stray text does not stop a schema.

Put a word and a number at a grid of places over a made-up PDF, and look at each parse that stays complete. Start with
a coarse grid, and make it finer afterwards, because the default one takes many minutes:

    uv run python libs/parser/tests/strays.py made-up.pdf --across 150 --down 48

On a rotated page it proves less, because the places and the text turn with the page.
"""

import sys
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from io import BytesIO
from itertools import product
from math import ceil
from pathlib import Path
from typing import TYPE_CHECKING

from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Complete, SchemaLibrary
from deterministic_parser.engine import read_pdf
from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from pypdf import PdfReader, PdfWriter

if TYPE_CHECKING:
    from collections.abc import Iterator

STRAYS = ("Paid", "7")
WORKERS = 4


@dataclass(frozen=True, slots=True, kw_only=True)
class Grid:
    """Where the texts are put, in points."""

    across: float = 50
    down: float = 12
    size: float = 9
    texts: tuple[str, ...] = STRAYS


@dataclass(frozen=True, slots=True)
class Stray:
    """A text at a place of a page, from the left and the top of its visible part to the start of the baseline."""

    page: int
    left: float
    baseline: float
    text: str


@dataclass(frozen=True, slots=True)
class Accepted:
    """A stray text with which the parse stays complete, the fields that it changed and the codes of the warnings."""

    stray: Stray
    changed: tuple[str, ...]
    warnings: tuple[str, ...]


def find_accepted(pdf: bytes, grid: Grid, library: SchemaLibrary = SHIPPED_LIBRARY) -> Iterator[Accepted]:
    """Tries every place, page by page. The PDF has to be complete without a stray text."""
    plain = read_pdf(pdf, library, DEFAULT_LIMITS)
    if not isinstance(plain, Complete):
        message = f"The PDF itself is not complete, but {plain.status}."
        raise ValueError(message)  # noqa: TRY004 -- the file is wrong, not the type of an argument
    with ProcessPoolExecutor(WORKERS) as pool:
        try_stray = partial(_try_stray, pdf, plain, grid.size, library)
        yield from filter(None, pool.map(try_stray, _list_strays(pdf, grid)))


def main() -> None:
    """Prints a line for each stray text that is accepted."""
    parser = ArgumentParser(description="Finds the places at which a stray text does not stop a schema.")
    parser.add_argument("file", type=Path, help="a made-up PDF that is read completely")
    parser.add_argument("--across", type=float, default=Grid().across, help="points between places on a line")
    parser.add_argument("--down", type=float, default=Grid().down, help="points between lines")
    parser.add_argument("--size", type=float, default=Grid().size, help="size of the text")
    options = parser.parse_args()
    grid = Grid(across=options.across, down=options.down, size=options.size)
    for accepted in find_accepted(options.file.read_bytes(), grid):
        stray = accepted.stray
        place = f"page {stray.page}, {stray.left:g} from the left, {stray.baseline:g} from the top"
        changed = ", ".join(accepted.changed) or "nothing"
        warnings = ", ".join(accepted.warnings) or "none"
        effect = f"changes {changed}; warnings: {warnings}"
        sys.stdout.write(f'{place}, "{stray.text}": {effect}\n')
        sys.stdout.flush()


def _list_strays(pdf: bytes, grid: Grid) -> Iterator[Stray]:
    pages = PdfReader(BytesIO(pdf)).pages
    for number, page in enumerate(pages, start=1):
        lefts = _list_places(page.cropbox.width, grid.across)
        baselines = _list_places(page.cropbox.height, grid.down)
        for baseline, left, text in product(baselines, lefts, grid.texts):
            yield Stray(number, left, baseline, text)


def _list_places(length: float, step: float) -> list[float]:
    count = ceil(length / step)
    return [step * number for number in range(1, count)]


def _try_stray(pdf: bytes, plain: Complete, size: float, library: SchemaLibrary, stray: Stray) -> Accepted | None:
    # Not `parse_pdf`, whose process for each file takes much longer than the parse.
    answer = read_pdf(_add_text(pdf, stray, size), library, DEFAULT_LIMITS)
    if not isinstance(answer, Complete):
        return None
    warnings = tuple(warning.code for warning in answer.warnings)
    return Accepted(stray, _list_changes(plain, answer), warnings)


def _list_changes(plain: Complete, answer: Complete) -> tuple[str, ...]:
    before = _list_fields(plain)
    after = _list_fields(answer)
    changed = (name for name in after if after[name] != before[name])
    return tuple(changed)


def _list_fields(answer: Complete) -> dict[str, object]:
    return {**answer.data.model_dump(), "variable_texts": answer.variable_texts}


def _add_text(pdf: bytes, stray: Stray, size: float) -> bytes:
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    page = writer.pages[stray.page - 1]
    visible = page.cropbox
    left = stray.left + float(visible.left)
    # The helper counts from the top of a page of its own height, whose corner is at zero.
    baseline = stray.baseline + PAGE_HEIGHT - float(visible.top)
    drawing = draw_text(left, baseline, stray.text, size)
    overlay = PdfReader(BytesIO(make_pdf(drawing))).pages[0]
    # Only what is inside the box of the overlay is drawn.
    overlay.mediabox = visible
    page.merge_page(overlay)
    changed = BytesIO()
    writer.write(changed)
    return changed.getvalue()


if __name__ == "__main__":
    main()
