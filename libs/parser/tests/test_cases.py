"""Reads every PDF in `cases` and compares the result with the expected one next to it.

A new case needs no code: `cases/<library>/<document type>/<name>/<version>/<case>/` holds `document.pdf` and
`expected.json`.
"""

import json
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from deterministic_parser import SHIPPED_LIBRARY, Ambiguous, SchemaLibrary, parse_pdf, serialize_result

if TYPE_CHECKING:
    from collections.abc import Mapping

CASES = Path(__file__).with_name("cases")
LIBRARIES: Mapping[str, SchemaLibrary] = MappingProxyType(
    {"tiny": SchemaLibrary("tiny_schemas"), "shipped": SHIPPED_LIBRARY}
)
PDFS = sorted(CASES.rglob("document.pdf"))
EMPTY: tuple[object, ...] = (None, [], {})
# Tells the reader why a result is as it is.
COMMENT = "comment"
# They do not have to be stated, because their places have many digits.
OPTIONAL_PARTS = frozenset(("images", "links"))


def name_case(path: Path) -> str:
    return str(path.parent.relative_to(CASES))


def drop_optional(part: Any) -> Any:  # noqa: ANN401 -- JSON can be anything
    """Leaves out what an expected result need not state: empty fields, and boxes, which nobody can read from a page."""
    if isinstance(part, list):
        return [drop_optional(entry) for entry in part]
    if not isinstance(part, dict):
        return part
    names = part.keys() - {"box"}
    fields = {name: drop_optional(part[name]) for name in names}
    return {name: field for name, field in fields.items() if field not in EMPTY}


@pytest.mark.own_process
@pytest.mark.parametrize("path", PDFS, ids=name_case)
def test_case(path: Path) -> None:
    library = LIBRARIES[path.relative_to(CASES).parts[0]]
    stated = path.with_name("expected.json").read_text(encoding="utf-8")
    expected = drop_optional(json.loads(stated))
    expected.pop(COMMENT, None)

    answer = parse_pdf(path.read_bytes(), library)

    filled = drop_optional(json.loads(serialize_result(answer)))
    assert {name: filled.get(name) for name in expected} == expected
    assert filled.keys() - expected.keys() - OPTIONAL_PARTS == set()


@pytest.mark.parametrize("path", PDFS, ids=name_case)
def test_at_most_one_schema_reads_it_completely(path: Path) -> None:
    assert not isinstance(parse_pdf(path.read_bytes(), SHIPPED_LIBRARY), Ambiguous)
