"""Tests of the service: it gives the answer of the command line."""

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from deterministic_parser import serialize_result
from made_pdfs import HELLO, encrypt, make_pdf
from serve_answers import ANSWERS

if TYPE_CHECKING:
    from running import Service

PARSER_COMMAND = Path(sys.executable).with_name("deterministic-parser")


@pytest.mark.parametrize(
    ("pdf", "status"),
    [
        (make_pdf(HELLO), "unknown_layout"),
        (make_pdf(b""), "no_readable_text"),
        (encrypt(make_pdf(HELLO), "secret"), "unreadable_file"),
        (b"no PDF", "unreadable_file"),
        (b"", "unreadable_file"),
    ],
    ids=["unknown layout", "no readable text", "encrypted", "not a PDF", "empty"],
)
def test_answer_equals_the_command_line(tmp_path: Path, service: Service, pdf: bytes, status: str) -> None:
    path = tmp_path / "invoice.pdf"
    path.write_bytes(pdf)
    process = subprocess.run(  # noqa: S603 -- the command and its arguments come from this file
        [PARSER_COMMAND, "parse", path], capture_output=True, check=False, encoding="utf-8"
    )

    answer = service.parse(pdf)

    assert answer.status == 200
    assert answer.headers["content-type"] == "application/json"
    assert answer.document["status"] == status
    assert answer.text == process.stdout.rstrip("\n")


@pytest.mark.parametrize("status", ["complete", "incomplete", "ambiguous"])
def test_answer_of_a_schema_is_written_like_the_command_line_does(prepared_service: Service, status: str) -> None:
    answer = prepared_service.parse(status.encode())

    assert answer.status == 200
    assert answer.document["status"] == status
    assert answer.text == serialize_result(ANSWERS[status.encode()])


def test_says_that_it_is_running(service: Service) -> None:
    answer = service.request("GET", "/")

    assert answer.status == 200
    assert answer.document == {"service": "deterministic-parser"}
