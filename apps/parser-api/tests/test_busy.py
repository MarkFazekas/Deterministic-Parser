"""Tests of the service: several files at once, and files that harm the parser."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, suppress
from functools import partial
from pathlib import Path
from signal import SIGKILL
from time import monotonic, sleep
from typing import TYPE_CHECKING

import pytest
from made_pdfs import HELLO, make_hanging_pdf, make_pdf
from running import Service, announce, read_answer, run_service

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

MEGABYTE = 1024 * 1024
HELLO_PDF = make_pdf(HELLO)
HANGING_PDF = make_hanging_pdf()

on_linux = pytest.mark.skipif(sys.platform != "linux", reason="it looks into the process with the tools of Linux")


@pytest.fixture(scope="module")
def single() -> Iterator[Service]:
    """Runs the service as if the machine had one processor core."""
    with run_service(env={**os.environ, "PYTHON_CPU_COUNT": "1"}) as running:
        yield running


def test_hanging_file_does_not_stop_the_service(service: Service) -> None:
    with ThreadPoolExecutor() as clients:
        hanging = clients.submit(service.parse, HANGING_PDF, "?max_seconds=3")

        assert service.parse(HELLO_PDF).outcome == "unknown_layout"
        assert not hanging.done()
        assert hanging.result().outcome == "timeout"


@on_linux
def test_crash_does_not_stop_the_service(single: Service) -> None:
    with ThreadPoolExecutor() as clients:
        crashing = clients.submit(single.parse, HANGING_PDF, "?max_seconds=30")
        worker = wait_for(lambda: find_workers(single))[0]
        os.kill(worker, SIGKILL)

        assert crashing.result().outcome == "crashed"
    assert single.parse(HELLO_PDF).outcome == "unknown_layout"


def test_waiting_does_not_count_towards_the_time_limit(single: Service) -> None:
    with ThreadPoolExecutor() as clients:
        started = monotonic()
        hanging = clients.submit(single.parse, HANGING_PDF, "?max_seconds=5")
        sleep(1)

        assert single.parse(HELLO_PDF, "?max_seconds=3").outcome == "unknown_layout"
        assert monotonic() - started > 5
        assert hanging.result().outcome == "timeout"


@on_linux
def test_only_as_many_files_as_cores_are_read_at_once() -> None:
    with run_service(env={**os.environ, "PYTHON_CPU_COUNT": "2"}) as service, ThreadPoolExecutor() as clients:
        parse = partial(service.parse, HANGING_PDF, "?max_seconds=2")
        answers = [clients.submit(parse) for _ in range(5)]
        counts = set()
        while not all(answer.done() for answer in answers):
            counts.add(len(find_workers(service)))
            sleep(0.01)

        assert max(counts) == 2
        assert {answer.result().outcome for answer in answers} == {"timeout"}


@on_linux
def test_waiting_uploads_do_not_fill_the_memory(single: Service) -> None:
    before = read_memory(single)
    with ThreadPoolExecutor() as clients, ExitStack() as uploads:
        hanging = clients.submit(single.parse, HANGING_PDF, "?max_seconds=4")
        wait_for(lambda: find_workers(single))
        for _ in range(30):
            connection = uploads.enter_context(single.start_upload(announce(10 * MEGABYTE)))
            assert connection.sock is not None
            connection.sock.settimeout(0.05)
            with suppress(TimeoutError):
                connection.send(bytes(10 * MEGABYTE - 1))

        assert not hanging.done()
        assert read_memory(single) - before < 60 * MEGABYTE
    assert single.parse(HELLO_PDF).status == 200


def test_slow_upload_does_not_hold_up_others(single: Service) -> None:
    with single.start_upload(announce(100), b"%PDF-"):
        started = monotonic()

        assert single.parse(HELLO_PDF).outcome == "unknown_layout"
        assert monotonic() - started < 20


def test_upload_that_stops_is_given_up(prepared_service: Service) -> None:
    with prepared_service.start_upload(announce(100), b"%PDF-") as connection:
        answer = read_answer(connection)

    answer.assert_refused(408)


def test_file_of_a_client_that_left_is_not_read(single: Service) -> None:
    with ThreadPoolExecutor() as clients:
        hanging = clients.submit(single.parse, HANGING_PDF, "?max_seconds=3")
        sleep(1)
        for _ in range(3):
            with single.start_upload(announce(len(HANGING_PDF)), HANGING_PDF):
                sleep(0.1)
        started = monotonic()

        assert single.parse(HELLO_PDF).outcome == "unknown_layout"
        assert monotonic() - started < 20
        assert hanging.result().outcome == "timeout"


def test_stopping_refuses_the_files_that_wait() -> None:
    with ThreadPoolExecutor() as clients:
        with run_service(env={**os.environ, "PYTHON_CPU_COUNT": "1"}) as service:
            hanging = clients.submit(service.parse, HANGING_PDF, "?max_seconds=7")
            sleep(1)
            waiting = clients.submit(service.parse, HANGING_PDF)
            sleep(1)
        waiting.result().assert_refused(503)
        hanging.result().assert_refused(503)
    assert "Traceback" not in "".join(service.log)  # noqa: WPS441 -- the log is complete only at the end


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
