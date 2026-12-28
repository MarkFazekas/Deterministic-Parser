"""Reads every PDF in `cases` and compares the result with the expected one next to it.

A new case needs no code: `cases/<library>/<document type>/<name>/<version>/<case>/` holds `document.pdf` and
`expected.json`.
"""

import json
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from deterministic_parser import SHIPPED_LIBRARY, SchemaLibrary, parse_pdf, serialize_result

if TYPE_CHECKING:
    from collections.abc import Mapping

CASES = Path(__file__).with_name("cases")
LIBRARIES: Mapping[str, SchemaLibrary] = MappingProxyType(
    {"tiny": SchemaLibrary("tiny_schemas"), "shipped": SHIPPED_LIBRARY}
)
PDFS = sorted(CASES.rglob("document.pdf"))


@pytest.mark.parametrize("path", PDFS, ids=[str(path.parent.relative_to(CASES)) for path in PDFS])
def test_case(path: Path) -> None:
    library = LIBRARIES[path.relative_to(CASES).parts[0]]
    expected = json.loads(path.with_name("expected.json").read_text(encoding="utf-8"))

    answer = json.loads(serialize_result(parse_pdf(path.read_bytes(), library)))

    # An empty field may be left out. Images and links do not have to be stated.
    unstated = {
        name for name, part in answer.items() if name not in expected and part and name not in {"images", "links"}
    }
    assert {name: answer.get(name) for name in expected} == expected
    assert unstated == set()
