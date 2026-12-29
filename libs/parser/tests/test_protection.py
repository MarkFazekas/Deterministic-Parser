"""Tests of the parse operation: how it protects its caller from a file and from a library."""

import os
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from time import monotonic, sleep
from typing import TYPE_CHECKING

import pytest
from checks import assert_unreadable
from deterministic_parser import (
    SHIPPED_LIBRARY,
    Limits,
    SchemaLibrary,
    UnknownLayout,
    UnreadableReason,
    parse_pdf,
)
from deterministic_parser.limits import LONGEST_SECONDS
from made_pdfs import HELLO, make_hanging_pdf, make_pdf

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.own_process

MEGABYTE = 1024 * 1024
HELLO_PDF = make_pdf(HELLO)
HANGING_CALLER = """
import pathlib, sys
from deterministic_parser import Limits, parse_pdf
parse_pdf(pathlib.Path(sys.argv[1]).read_bytes(), limits=Limits(max_seconds=2))
"""


class CrashingLibrary(SchemaLibrary):
    """Ends the process that receives it, like a fault in native code."""

    def __reduce__(self) -> tuple[Callable[[], None], tuple[()]]:  # noqa: WPS603 -- pickle has no simpler hook
        """Makes the receiver call `abort` instead of building the library."""
        return os.abort, ()


class QuittingLibrary(SchemaLibrary):
    """Ends the process that receives it as if all was well."""

    def __reduce__(self) -> tuple[Callable[[int], None], tuple[int]]:  # noqa: WPS603 -- pickle has no simpler hook
        """Makes the receiver exit with code 0 instead of building the library."""
        return sys.exit, (0,)


class NoisyLibrary(SchemaLibrary):
    """Writes to the standard output of the process that receives it, like native code does."""

    def __reduce__(self) -> tuple[Callable[[], SchemaLibrary], tuple[()]]:  # noqa: WPS603 -- pickle has no simpler hook
        """Makes the receiver write before it has the library."""
        return write_noise, ()


def write_noise() -> SchemaLibrary:
    os.write(1, b"noise")
    return SHIPPED_LIBRARY


def test_crash_is_a_result() -> None:
    assert_unreadable(HELLO_PDF, UnreadableReason.CRASHED, library=CrashingLibrary())


def test_missing_answer_is_a_crash() -> None:
    assert_unreadable(HELLO_PDF, UnreadableReason.CRASHED, library=QuittingLibrary())


def test_native_output_does_not_harm_the_answer() -> None:
    assert parse_pdf(HELLO_PDF, NoisyLibrary()) == UnknownLayout()


def test_working_directory_may_be_gone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "gone"
    folder.mkdir()
    monkeypatch.chdir(folder)
    monkeypatch.syspath_prepend("")
    folder.rmdir()

    assert parse_pdf(HELLO_PDF) == UnknownLayout()


def test_import_folder_may_have_a_separator(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / f"a{os.pathsep}b"
    folder.mkdir()
    (folder / "far_library.py").write_text(
        "from deterministic_parser import SchemaLibrary\nclass Far(SchemaLibrary): ..."
    )
    monkeypatch.syspath_prepend(folder)

    library = import_module("far_library").Far()
    assert parse_pdf(HELLO_PDF, library) == UnknownLayout()


def test_hanging_file_is_stopped() -> None:
    started = monotonic()

    assert_unreadable(make_hanging_pdf(), UnreadableReason.TIMEOUT, limits=Limits(max_seconds=3))

    assert monotonic() - started < 10


@pytest.mark.skipif(sys.platform != "linux", reason="it looks for the process with the tools of Linux")
def test_hanging_file_stops_without_its_caller(tmp_path: Path) -> None:
    path = tmp_path / "hanging.pdf"
    path.write_bytes(make_hanging_pdf())
    caller = subprocess.Popen(  # noqa: S603 -- the command and its arguments come from this file
        [sys.executable, "-c", HANGING_CALLER, path]
    )
    worker = wait_for(lambda: find_child(caller.pid))

    caller.kill()
    caller.wait()

    assert is_running(worker)
    assert wait_for(lambda: not is_running(worker))


@pytest.mark.skipif(sys.platform != "linux", reason="other systems do not enforce the limit")
def test_memory_limit() -> None:
    drawing = HELLO + bytes(300 * MEGABYTE)

    assert_unreadable(
        make_pdf(drawing),
        UnreadableReason.TOO_MUCH_MEMORY,
        limits=Limits(max_memory_bytes=300 * MEGABYTE),
    )


def test_memory_limit_beyond_the_system_is_its_highest() -> None:
    limits = Limits(max_memory_bytes=2**70)

    assert parse_pdf(HELLO_PDF, limits=limits) == UnknownLayout()


def test_longest_time_limit_works() -> None:
    assert parse_pdf(HELLO_PDF, limits=Limits(max_seconds=LONGEST_SECONDS)) == UnknownLayout()


def test_system_without_limits_works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "resource.py").write_text("raise ImportError")
    monkeypatch.syspath_prepend(tmp_path)

    assert parse_pdf(HELLO_PDF) == UnknownLayout()


def find_child(parent: int) -> str:
    return Path(f"/proc/{parent}/task/{parent}/children").read_text().strip()


def is_running(process: str) -> bool:
    return Path("/proc", process).exists()


def wait_for[Found](find: Callable[[], Found]) -> Found:
    end = monotonic() + 20
    while monotonic() < end:
        found = find()
        if found:
            return found
        sleep(0.05)
    pytest.fail("waited too long")
