"""Tests of the real command."""

import json
import subprocess
import sys
from itertools import repeat
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from made_pdfs import HELLO, make_hanging_pdf, make_pdf

if TYPE_CHECKING:
    from collections.abc import Mapping

MEGABYTE = 1024 * 1024
COMMAND = Path(sys.executable).with_name("deterministic-parser")
EMPTY_ENVELOPE: Mapping[str, object] = MappingProxyType(
    {"schema_version": None, "data": None, "warnings": [], "variable_texts": [], "images": [], "links": []},
)


def run_command(*arguments: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 -- the command and its arguments come from this file
        [COMMAND, *arguments], capture_output=True, check=False, encoding="utf-8"
    )


@pytest.mark.parametrize(
    ("pdf", "exit_code", "specific"),
    [
        (make_pdf(HELLO), 5, {"status": "unknown_layout"}),
        (make_pdf(b""), 6, {"status": "no_readable_text"}),
        (b"", 7, {"status": "unreadable_file", "reason": "empty", "message": "The file is empty."}),
    ],
    ids=["unknown layout", "no readable text", "unreadable file"],
)
def test_output_and_exit_code(tmp_path: Path, pdf: bytes, exit_code: int, specific: dict[str, str]) -> None:
    path = tmp_path / "invoice.pdf"
    path.write_bytes(pdf)

    process = run_command("parse", path)

    assert json.loads(process.stdout) == {**EMPTY_ENVELOPE, **specific}
    assert process.stderr == ""
    assert process.returncode == exit_code


@pytest.mark.parametrize("arguments", ["", "parse", "parse missing.pdf", "parse .", "parse --max-pages 0 invoice.pdf"])
def test_wrong_call_is_not_a_result(arguments: str) -> None:
    process = run_command(*arguments.split())

    assert process.returncode == 2
    assert process.stdout == ""
    assert process.stderr


@pytest.mark.parametrize(
    ("pdf", "options"),
    [
        (make_pdf(*repeat(HELLO, 251)), "--max-pages 251"),
        (make_pdf(HELLO).ljust(11 * MEGABYTE), "--max-megabytes 11"),
    ],
    ids=["pages", "size"],
)
def test_limit_can_be_raised(tmp_path: Path, pdf: bytes, options: str) -> None:
    path = tmp_path / "large.pdf"
    path.write_bytes(pdf)

    assert run_command("parse", path).returncode == 7
    assert run_command("parse", path, *options.split()).returncode == 5


@pytest.mark.parametrize(
    ("pdf", "options", "reason"),
    [
        (make_hanging_pdf(), "--max-seconds 1", "timeout"),
        pytest.param(
            make_pdf(HELLO + bytes(300 * MEGABYTE)),
            "--max-memory-megabytes 300",
            "too_much_memory",
            marks=pytest.mark.skipif(sys.platform != "linux", reason="other systems do not enforce the limit"),
        ),
    ],
    ids=["time", "memory"],
)
def test_other_limits_reach_the_parser(tmp_path: Path, pdf: bytes, options: str, reason: str) -> None:
    path = tmp_path / "costly.pdf"
    path.write_bytes(pdf)

    process = run_command("parse", path, *options.split())

    assert json.loads(process.stdout)["reason"] == reason
