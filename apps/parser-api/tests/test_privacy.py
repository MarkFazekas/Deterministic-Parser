"""Tests of the service: nothing of an upload is stored or logged."""

import os
import re
import resource
import sys

import pytest
from made_pdfs import HELLO, make_hanging_pdf, make_pdf
from running import Service, run_service

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="it forbids writing with the tools of Linux")

SECRET = "Brightwater"
SECRET_PDF = make_pdf(HELLO.replace(b"Hello", SECRET.encode()))
NAME = {"Content-Disposition": f'attachment; filename="{SECRET}.pdf"'}
# Coverage would write a file.
QUIET_ENV = {name: text for name, text in os.environ.items() if not name.startswith("COVERAGE")}


def forbid_files(service: Service) -> None:
    """Makes every write to a file fail, also in the processes that the service starts later."""
    resource.prlimit(service.process.pid, resource.RLIMIT_FSIZE, (0, 0))


def test_nothing_is_stored_or_logged() -> None:
    with run_service(env=QUIET_ENV) as service:
        forbid_files(service)

        assert service.parse(SECRET_PDF.ljust(9 * 1024 * 1024), headers=NAME).document["status"] == "unknown_layout"
        assert service.parse(SECRET_PDF[:-300], headers=NAME).document["status"] == "unreadable_file"
        hanging = make_hanging_pdf() + SECRET.encode()
        assert service.parse(hanging, "?max_seconds=1", NAME).document["reason"] == "timeout"
        assert service.parse(SECRET_PDF.ljust(11 * 1024 * 1024), headers=NAME).status == 413
        assert service.parse(SECRET_PDF, f"?{SECRET}={SECRET}").status == 422
        assert service.parse(SECRET_PDF, headers={"Content-Type": SECRET}).status == 415
        assert service.request("POST", f"/{SECRET}.pdf", SECRET_PDF).status == 404
        with service.start_upload({"Content-Length": "9999", **NAME}, SECRET_PDF):
            pass
        assert service.request("GET", "/").status == 200

    assert service.log == ["", ""]


def test_failure_of_the_service_logs_only_its_place(prepared_command: tuple[str, ...]) -> None:
    with run_service(command=prepared_command, env=QUIET_ENV) as service:
        forbid_files(service)

        answer = service.parse(SECRET_PDF, headers={**NAME, "Origin": "http://localhost:4200"})

        assert answer.status == 500
        assert list(answer.document) == ["detail"]
        assert answer.headers["access-control-allow-origin"] == "http://localhost:4200"
        assert service.parse(b"complete").status == 200

    output = "".join(service.log)
    assert SECRET not in answer.text + output
    assert "RuntimeError" in output
    assert re.search(r"serve_answers\.py.*line \d+", output)
