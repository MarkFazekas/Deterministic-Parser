"""Tests of the values that a limit may have."""

import math
import sys

import pytest
from deterministic_parser import DEFAULT_LIMITS, Limits

MEGABYTE = 1024 * 1024


@pytest.mark.parametrize("seconds", [0, math.nan, math.inf, 10_000_000])
def test_time_limit_has_a_range(seconds: float) -> None:
    with pytest.raises(ValueError, match="max_seconds must be"):
        Limits(max_seconds=seconds)


def test_other_limits_have_a_range() -> None:
    with pytest.raises(ValueError, match="max_bytes must be"):
        Limits(max_bytes=sys.maxsize + 1)
    with pytest.raises(ValueError, match="max_pages must be"):
        Limits(max_pages=0)
    with pytest.raises(ValueError, match="max_memory_bytes must be"):
        Limits(max_memory_bytes=0)


def test_limits_by_default() -> None:
    gigabyte = 1024 * MEGABYTE

    assert Limits(10 * MEGABYTE, 250, 60, max_memory_bytes=gigabyte) == DEFAULT_LIMITS
