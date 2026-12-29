"""Tests of the parse operation: a crash does not store the PDF in a crash report of the system.

They look at the process instead of crashing it, so that a failure leaves nothing behind.
"""

import sys
from ctypes import CDLL
from importlib import import_module
from typing import TYPE_CHECKING

import pytest
from deterministic_parser import SHIPPED_LIBRARY, SchemaLibrary, UnknownLayout, parse_pdf
from made_pdfs import HELLO, make_pdf

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.own_process

PR_GET_DUMPABLE = 3


class InspectingLibrary(SchemaLibrary):
    """Looks at the process that receives it."""

    def __reduce__(self) -> tuple[Callable[[], SchemaLibrary], tuple[()]]:  # noqa: WPS603 -- pickle has no simpler hook
        """Makes the receiver check itself before it has the library."""
        return expect_no_core_dump, ()


def expect_no_core_dump() -> SchemaLibrary:
    """Fails in a process whose memory the system would store after a crash."""
    limits = import_module("resource")
    is_dumpable = CDLL(None).prctl(PR_GET_DUMPABLE, 0, 0, 0, 0)
    if is_dumpable or limits.getrlimit(limits.RLIMIT_CORE)[0] > 1:
        sys.exit(1)
    return SHIPPED_LIBRARY


@pytest.mark.skipif(sys.platform != "linux", reason="it asks the system with a call of Linux")
def test_crash_would_not_store_the_file() -> None:
    assert parse_pdf(make_pdf(HELLO), InspectingLibrary()) == UnknownLayout()
