"""Tests of the service: nothing of an upload is stored or logged."""

import os
import re
import resource
import sys
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from made_pdfs import HELLO, fill_up, make_hanging_pdf, make_pdf
from running import Service, announce, run_service

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="it forbids writing with the tools of Linux")

MEGABYTE = 1024 * 1024
SECRET = "Brightwater"  # noqa: S105 -- no password, but the text to look for
MARK = SECRET.encode()
# The drawing is compressed, so the text is there once more as it is.
PRIVATE_PDF = b"%b%% %b" % (make_pdf(HELLO.replace(b"Hello", MARK)), MARK)
HANGING_PDF = b"%b%% %b" % (make_hanging_pdf(), MARK)
HEADERS: Mapping[str, str] = MappingProxyType(
    {"Content-Disposition": f'attachment; filename="{SECRET}.pdf"', "Origin": "http://localhost:4200"}
)


@pytest.fixture(scope="module")
def env() -> Mapping[str, str]:
    """Leaves out the measuring of the coverage, which writes a file."""
    names = [name for name in os.environ if not name.startswith("COVERAGE")]
    return {name: os.environ[name] for name in names}


@pytest.fixture(scope="module")
def closed_service(env: Mapping[str, str]) -> Iterator[Service]:
    """Runs a service that cannot store anything, and expects at the end that it wrote nothing."""
    with run_service(env=env) as running:
        forbid_files(running)
        yield running
    assert running.log == ["", ""]


@pytest.mark.parametrize(
    ("pdf", "query", "outcome"),
    [
        (fill_up(PRIVATE_PDF, 9 * MEGABYTE), "", "unknown_layout"),
        (b"%%PDF-%b" % MARK, "", "damaged"),
        (HANGING_PDF, "?max_seconds=1", "timeout"),
        (PRIVATE_PDF.ljust(11 * MEGABYTE), "", "too_large"),
    ],
    ids=["read", "damaged", "hanging", "too large"],
)
def test_pdf_leaves_nothing(closed_service: Service, pdf: bytes, query: str, outcome: str) -> None:
    assert closed_service.parse(pdf, query, HEADERS).outcome == outcome


def test_wrong_request_leaves_nothing(closed_service: Service) -> None:
    closed_service.parse(PRIVATE_PDF, f"?{SECRET}={SECRET}").assert_refused(422)
    closed_service.parse(PRIVATE_PDF, headers={"Content-Type": SECRET}).assert_refused(415)
    closed_service.parse(PRIVATE_PDF, headers={"Origin": SECRET}).assert_refused(403)
    closed_service.request("POST", f"/{SECRET}.pdf", PRIVATE_PDF).assert_refused(404)


def test_broken_upload_leaves_nothing(closed_service: Service) -> None:
    with closed_service.start_upload({**announce(9999), **HEADERS}, PRIVATE_PDF) as connection:
        connection.close()

    assert closed_service.get("/").status == 200


def test_crash_would_not_store_what_the_service_holds(closed_service: Service) -> None:
    process = Path("/proc", str(closed_service.process.pid))
    limits = (process / "limits").read_text()

    assert re.search(r"Max core file size +[01] +[01] ", limits)
    # The system gives the files of a process that it must not dump to root.
    assert (process / "status").stat().st_uid == 0


def test_failure_of_the_service_logs_only_its_place(prepared_command: tuple[str, ...], env: Mapping[str, str]) -> None:
    with run_service(command=prepared_command, env=env) as service:
        forbid_files(service)
        answer = service.parse(PRIVATE_PDF, headers=HEADERS)
        assert service.parse(b"complete").outcome == "complete"
    output = "".join(service.log)  # noqa: WPS441 -- the log is complete only when the service has stopped

    answer.assert_refused(500)
    assert answer.headers["access-control-allow-origin"] == HEADERS["Origin"]
    assert SECRET not in answer.text + output
    assert re.search(r"RuntimeError:\n(.*\n)*.*serve_answers\.py.*line \d+", output)


def forbid_files(service: Service) -> None:
    """Makes every write to a file fail, also in the processes that the service starts later."""
    resource.prlimit(service.process.pid, resource.RLIMIT_FSIZE, (0, 0))
