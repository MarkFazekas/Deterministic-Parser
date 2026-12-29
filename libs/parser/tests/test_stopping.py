"""Tests of the parse operation: another thread can stop it."""

from threading import Timer
from time import monotonic

import pytest
from deterministic_parser import Limits, ParseStoppedError, ParseStopper, parse_pdf
from made_pdfs import HELLO, make_hanging_pdf, make_pdf

pytestmark = pytest.mark.own_process


def test_parse_can_be_stopped() -> None:
    stopper = ParseStopper()
    Timer(1, stopper.stop).start()
    started = monotonic()

    with pytest.raises(ParseStoppedError):
        parse_pdf(make_hanging_pdf(), limits=Limits(max_seconds=30), stopper=stopper)

    assert monotonic() - started < 10


def test_parse_can_be_stopped_before_it_starts() -> None:
    stopper = ParseStopper()
    stopper.stop()

    with pytest.raises(ParseStoppedError):
        parse_pdf(make_pdf(HELLO), stopper=stopper)
