"""Tests of the service: several files at once, and files that harm the parser."""

import os
import sys
from contextlib import ExitStack, contextmanager, suppress
from pathlib import Path
from select import select
from signal import SIGCONT, SIGHUP, SIGINT, SIGKILL, SIGTERM, Signals
from subprocess import TimeoutExpired
from time import monotonic, sleep
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from made_pdfs import HELLO, make_hanging_pdf, make_pdf
from running import COMMAND, Service, announce, read_answer, run_service

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
    from contextlib import AbstractContextManager
    from http.client import HTTPConnection

MEGABYTE = 1024 * 1024
HELLO_PDF = make_pdf(HELLO)
HANGING_PDF = make_hanging_pdf()
READ = "unknown_layout"
SINGLE_CORE: Mapping[str, str] = MappingProxyType({**os.environ, "PYTHON_CPU_COUNT": "1"})
TWO_CORES: Mapping[str, str] = MappingProxyType({**os.environ, "PYTHON_CPU_COUNT": "2"})
# A file with this limit hangs longer than any client waits for its answer. So a test needs no clock: a request that has
# to wait for the file fails, and one that does not may take as long as the machine needs.
ENDLESS = "?max_seconds=600"
ALLOW_ENDLESS = ("--max-seconds", "600")

on_linux = pytest.mark.skipif(sys.platform != "linux", reason="it looks into the process with the tools of Linux")


@pytest.fixture(scope="module")
def single() -> Iterator[Service]:
    """Runs the service as if the machine had one processor core."""
    with run_service(*ALLOW_ENDLESS, env=SINGLE_CORE) as running:
        yield running


@on_linux
def test_hanging_file_does_not_stop_the_service() -> None:
    with (
        run_service(*ALLOW_ENDLESS, env=TWO_CORES) as service,
        service.enter_queue(HELLO_PDF) as waiting,
        hang(service) as hanging,
    ):
        waiting.send(HELLO_PDF)
        assert read_answer(waiting).outcome == READ
        assert service.parse(HELLO_PDF).outcome == READ
        assert service.get("/").status == 200
        assert not has_answer(hanging)


@on_linux
def test_crash_does_not_stop_the_service(single: Service) -> None:
    with hang(single) as crashing:
        os.kill(find_workers(single)[0], SIGKILL)

        assert read_answer(crashing).outcome == "crashed"
    assert single.parse(HELLO_PDF).outcome == READ


@on_linux
def test_waiting_does_not_count_towards_the_time_limit(single: Service) -> None:
    with single.enter_queue(HANGING_PDF, "?max_seconds=2") as waiting:
        with hang(single) as hanging:
            waiting.send(HANGING_PDF)
            sleep(3)
            assert not has_answer(waiting)
            assert not has_answer(hanging)
            released = monotonic()

        assert read_answer(waiting).outcome == "timeout"
        assert monotonic() - released >= 2


@on_linux
def test_only_as_many_files_as_cores_are_read_at_once() -> None:
    with run_service(*ALLOW_ENDLESS, env=TWO_CORES) as service, ExitStack() as uploads:
        for _ in range(5):
            uploads.enter_context(upload_endless(service))
        wait_for(lambda: len(find_workers(service)) >= 2)
        # Time for a third one to start, if the service let it.
        sleep(1)

        assert len(find_workers(service)) == 2


@on_linux
def test_waiting_uploads_do_not_fill_the_memory(single: Service) -> None:
    before = read_memory(single)
    with hang(single) as hanging, ExitStack() as uploads:
        for _ in range(30):
            connection = uploads.enter_context(single.start_upload(announce(10 * MEGABYTE)))
            assert connection.sock is not None
            connection.sock.settimeout(0.05)
            with suppress(TimeoutError):
                connection.send(bytes(10 * MEGABYTE - 1))

        assert read_memory(single) - before < 60 * MEGABYTE
        assert not has_answer(hanging)
    assert single.parse(HELLO_PDF).status == 200


def test_slow_upload_does_not_hold_up_others(single: Service) -> None:
    with single.start_upload(announce(100), b"%PDF-") as uploading:
        assert single.parse(HELLO_PDF).outcome == READ
        assert not has_answer(uploading)


def test_upload_that_stops_is_given_up(prepared_service: Service) -> None:
    with prepared_service.start_upload(announce(100), b"%PDF-") as connection:
        answer = read_answer(connection)

    answer.assert_refused(408)


@on_linux
def test_file_of_a_client_that_left_is_not_read(single: Service) -> None:
    with hang(single):
        for _ in range(3):
            with upload_endless(single):
                sleep(0.1)

    assert single.parse(HELLO_PDF).outcome == READ


def test_upload_that_trickles_is_given_up(prepared_service: Service) -> None:
    started = monotonic()
    with prepared_service.start_upload(announce(1000), b"%PDF-", "?max_megabytes=1") as connection:
        assert connection.sock is not None
        while not select([connection.sock], [], [], 0.2)[0]:
            assert monotonic() - started < 20
            connection.send(b"x")
        read_answer(connection).assert_refused(408)


@on_linux
def test_parse_ends_when_its_client_leaves(single: Service) -> None:
    with hang(single) as leaving:
        assert not has_answer(leaving)

    assert single.parse(HELLO_PDF).outcome == READ


@on_linux
@pytest.mark.parametrize("stop_signal", [SIGINT, SIGTERM, SIGHUP])
def test_stopping_ends_every_file(stop_signal: Signals) -> None:
    exit_code = 0 if stop_signal == SIGINT else -stop_signal
    with ExitStack() as uploads:
        # If a file went on, the service would not end in time.
        with run_service(*ALLOW_ENDLESS, env=SINGLE_CORE, stop_signal=stop_signal, exit_code=exit_code) as service:
            reading = uploads.enter_context(hang(service))
            worker = find_workers(service)[0]
            waiting = uploads.enter_context(service.enter_queue(HANGING_PDF, ENDLESS))
            waiting.send(HANGING_PDF)
            sleep(1)
        # The system may need a moment to clear away a process that has ended.
        assert wait_for(lambda: not Path(f"/proc/{worker}").exists())
        read_answer(reading).assert_refused(503)
        read_answer(waiting).assert_refused(503)
    assert "Traceback" not in "".join(service.log)  # noqa: WPS441 -- the log is complete only at the end


@on_linux
def test_service_that_does_not_stop_is_killed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("running.STOP_SECONDS", 1)
    with ExitStack() as uploads, ExitStack() as services:
        # This signal stops nothing.
        service = services.enter_context(run_service(*ALLOW_ENDLESS, env=SINGLE_CORE, stop_signal=SIGCONT))
        uploads.enter_context(hang(service))
        worker = find_workers(service)[0]

        with pytest.raises(TimeoutExpired):
            services.close()
        assert wait_for(lambda: not Path(f"/proc/{worker}").exists())


@on_linux
def test_service_outlives_its_terminal_when_told_to() -> None:
    with run_service(command=("nohup", COMMAND)) as service:
        service.process.send_signal(SIGHUP)

        assert service.parse(HELLO_PDF).outcome == READ


def upload_endless(service: Service) -> AbstractContextManager[HTTPConnection]:
    """Sends a file that hangs until its client leaves, at the end of the block."""
    return service.start_upload(announce(len(HANGING_PDF)), HANGING_PDF, ENDLESS)


@contextmanager
def hang(service: Service) -> Iterator[HTTPConnection]:
    """Runs the block while the service reads a file that hangs."""
    # The process of an earlier test may still be ending, and would be taken for that of this file.
    wait_for(lambda: not find_workers(service))
    with upload_endless(service) as connection:
        wait_for(lambda: find_workers(service))
        yield connection


def has_answer(connection: HTTPConnection) -> bool:
    """Tells whether the service has written anything, without waiting for it."""
    return bool(select([connection.sock], [], [], 0)[0])


def find_workers(service: Service) -> list[int]:
    # The service starts a worker from any of its threads.
    children = Path(f"/proc/{service.process.pid}/task").glob("*/children")
    found: list[int] = []
    for path in children:
        # A thread may end meanwhile.
        with suppress(FileNotFoundError, ProcessLookupError):
            found += map(int, path.read_text().split())
    return found


def read_memory(service: Service) -> int:
    sizes = Path(f"/proc/{service.process.pid}/statm").read_text().split()
    return int(sizes[1]) * os.sysconf("SC_PAGE_SIZE")


def wait_for[Found](find: Callable[[], Found]) -> Found:
    end = monotonic() + 20
    while monotonic() < end:
        found = find()
        if found:
            return found
        sleep(0.05)
    pytest.fail("waited too long")
