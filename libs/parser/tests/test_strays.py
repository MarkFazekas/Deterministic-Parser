"""Tests the scan with stray texts."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import pytest
from made_orders import MadeOrder, make_order
from made_pdfs import draw_lines, make_pdf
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


def test_lists_only_the_strays_that_stay_complete(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Hello"))
    grid = Grid(across=200, down=400, texts=("Paid",))

    accepted = find_accepted(pdf, grid, make_library({"left": READ_LEFT_HALF}))

    # Those at 400 points from the left are leftovers.
    assert list(accepted) == [
        Accepted(Stray(1, 200, 400, "Paid"), ("variable_texts",), ()),
        Accepted(Stray(1, 200, 800, "Paid"), ("variable_texts",), ()),
    ]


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
