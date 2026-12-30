"""Tests of the places that each design of billingo has with its own tolerance."""

from dataclasses import replace

import pytest
from billingo_all import BLUE, FIRST, GREY, Design

LEFT = 38.4
DOUBT = 0.1


@pytest.mark.parametrize(
    ("design", "top", "size", "tolerance"),
    [
        (FIRST, 780.5, 7.2, 0.8),
        (GREY, 788.8, 6, 1.1),
        (BLUE, 788.4, 6, 0.8),
    ],
)
def test_place_of_the_legal_note(design: Design, top: float, size: float, tolerance: float) -> None:
    end = top + tolerance
    near = (1, LEFT, end - DOUBT, "Kite", size)
    far = (1, LEFT, end + DOUBT, "Kite", size)

    noted = design.vary(legal=(), extra=(near,))
    assert not design.list_warnings(noted)
    assert design.list_leftovers(replace(noted, extra=(far,))) == ["Kite"]


@pytest.mark.parametrize(
    ("design", "tolerance"),
    [
        (FIRST, 1.2),
        (GREY, 1.4),
        (BLUE, 1.2),
    ],
)
def test_place_of_the_stamp(design: Design, tolerance: float) -> None:
    near = design.vary(stamp_shift=tolerance - DOUBT)
    far = design.vary(stamp_shift=tolerance + DOUBT)

    assert design.read_fields(near)["stamp"] == "PAID"
    assert design.list_leftovers(far) == ["PAID"]
