"""Tests of the real command."""

import json
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

import pytest
from made_pdfs import HELLO, make_pdf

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


@pytest.mark.parametrize("arguments", ["", "parse", "parse missing.pdf", "parse ."])
def test_wrong_call_is_not_a_result(arguments: str) -> None:
    process = run_command(*arguments.split())

    assert process.returncode == 2
    assert process.stdout == ""
    assert process.stderr
