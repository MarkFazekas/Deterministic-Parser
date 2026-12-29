"""Tests the scan with stray texts."""

from __future__ import annotations

import sys
from io import BytesIO
from typing import TYPE_CHECKING

import pytest
from made_orders import MadeOrder, make_order
from made_pdfs import draw_lines, make_pdf
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from strays import Accepted, Grid, Stray, find_accepted, main

if TYPE_CHECKING:
    from pathlib import Path

    from conftest import MakeLibrary

# Reads the first line, takes everything in the left half as a notice, and leaves the rest.
READ_LEFT_HALF = """
lines = page.lines
document.data.read("text", lines[0])
for line in lines[1:]:
    if line.right < 300:
        document.variable_text("notice", line)
"""

READ_EVERYTHING = 'document.data.read("text", *page.lines)'


def test_lists_only_the_strays_that_stay_complete(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Hello"))
    grid = Grid(across=200, down=400, texts=("Paid",))

    accepted = find_accepted(pdf, grid, make_library({"left": READ_LEFT_HALF}))

    # Those at 400 points from the left are leftovers.
    assert list(accepted) == [
        Accepted(Stray(1, 200, 400, "Paid"), ("variable_texts",), ()),
        Accepted(Stray(1, 200, 800, "Paid"), ("variable_texts",), ()),
    ]


@pytest.mark.parametrize(
    ("box", "baselines"),
    [
        # US Letter, which is wider and shorter than the page of the helper.
        ((0, 0, 612, 792), (390, 780)),
        # A page that is larger, and whose corner is not at zero.
        ((100, -158, 900, 1042), (390, 780, 1170)),
    ],
)
def test_reaches_every_place_of_a_page(
    make_library: MakeLibrary,
    box: tuple[float, ...],
    baselines: tuple[float, ...],
) -> None:
    pdf = make_pdf(draw_lines("Hello", left=150))
    grid = Grid(across=600, down=390, size=4, texts=("7",))
    library = make_library({"everything": READ_EVERYTHING})

    accepted = list(find_accepted(_resize(pdf, box), grid, library))

    strays = [Stray(1, 600, baseline, "7") for baseline in baselines]
    assert [found.stray for found in accepted] == strays
    # A text outside the drawn page would change nothing and cause the warning "invisible_text".
    assert all(found.changed == ("text",) for found in accepted)
    assert not any(found.warnings for found in accepted)


def test_needs_a_complete_pdf(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Hello"))
    accepted = find_accepted(pdf, Grid(), make_library({"nothing": "pass"}))

    with pytest.raises(ValueError, match="incomplete"):
        next(accepted)


def test_prints_a_line_for_each_accepted_stray(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    order = tmp_path / "order.pdf"
    order.write_bytes(make_order(MadeOrder()))
    # The first place is one space behind the description of the payment, which is free text.
    options = ("--across", "250", "--down", "384")
    monkeypatch.setattr(sys, "argv", ["strays.py", str(order), *options])

    main()

    place = "page 1, 250 from the left, 384 from the top"
    effect = "changes payments; warnings: ambiguous_currency"
    printed = capsys.readouterr().out
    assert printed == f'{place}, "Paid": {effect}\n{place}, "7": {effect}\n'


def _resize(pdf: bytes, box: tuple[float, ...]) -> bytes:
    """Gives the first page another size."""
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    writer.pages[0].mediabox = RectangleObject(box)
    changed = BytesIO()
    writer.write(changed)
    return changed.getvalue()
