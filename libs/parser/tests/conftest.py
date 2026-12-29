"""What every test uses: small schema libraries, and a parse that does not start a process each time.

A new process takes ten times as long as the reading of a made document, because it loads the parser first. So a test
that asks the shipped library with the limits by default reads in the process of the tests, with the same engine. Every
other parse has its own process, as in the product. So has every test with the mark `own_process`: those of the process
itself, `test_file_at_the_limits_is_read`, which needs the limits of time and memory, and the one that reads every case.
"""

import pickle
from io import BytesIO
from textwrap import dedent, indent
from typing import TYPE_CHECKING, Protocol

import pytest
from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Limits, SchemaLibrary, parsing
from deterministic_parser.engine import read_pdf

if TYPE_CHECKING:
    from pathlib import Path

    from deterministic_parser import ParseResult, ParseStopper

READ_IN_PROCESS = "_read_in_process"

DOCUMENT_TYPE = """
from deterministic_parser.schema import DocumentType
from pydantic import BaseModel
class Base(BaseModel): ...
DOCUMENT_TYPE = DocumentType(model=Base, check=lambda first_page: {check})
"""
CHECK = """
def check(first_page): return {check}
"""
SCHEMA = """
from datetime import date
from decimal import Decimal
from deterministic_parser.schema import Columns, Label, Schema, SchemaError
from pydantic import BaseModel
from {package}.{kind}.document_type import Base
LABELS = ({labels})
class Row(BaseModel):
    text: str
class Data({parent}):
    text: str | None = None
    total: Decimal | None = None
    rows: tuple[Row, ...] = ()
def read(document):
    page = document.pages[0]
{body}
SCHEMA = Schema(model=Data, read=read, labels=LABELS)
"""


@pytest.fixture(autouse=True)
def _read_shipped_layouts_here(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.node.get_closest_marker("own_process") is not None:
        return
    read_in_process = getattr(parsing, READ_IN_PROCESS)

    def read(task: bytes, max_seconds: float, stopper: ParseStopper) -> ParseResult:  # noqa: WPS430 -- it needs the original
        pdf, library, limits = _unpack(task)
        if (library, limits) == (SHIPPED_LIBRARY, DEFAULT_LIMITS):
            return _copy(read_pdf(pdf, library, limits))
        answer: ParseResult = read_in_process(task, max_seconds, stopper)
        return answer

    monkeypatch.setattr(parsing, READ_IN_PROCESS, read)


def _unpack(task: bytes) -> tuple[bytes, SchemaLibrary, Limits]:
    """Returns what a new process would receive, except for the search path of this one."""
    parts = BytesIO(task)
    pickle.load(parts)  # noqa: S301 -- it comes from this process
    limits: Limits = pickle.load(parts)  # noqa: S301 -- it comes from this process
    pdf, library = pickle.load(parts)  # noqa: S301 -- it comes from this process
    return pdf, library, limits


def _copy(answer: ParseResult) -> ParseResult:
    """Sends a result as if to another process, so that one that cannot be sent fails."""
    copied: ParseResult = pickle.loads(pickle.dumps(answer))  # noqa: S301 -- it comes from this process
    return copied


class MakeLibrary(Protocol):
    """Makes a library from the bodies of `read`, by the names of the schemas."""

    def __call__(
        self,
        bodies: dict[str, str],
        *,
        check: str = "True",
        type_check: str = "True",
        parent: str = "Base",
        labels: str = "",
    ) -> SchemaLibrary:
        """Writes the library; a name may start with the document type, as in `letter/first`."""


@pytest.fixture
def make_library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> MakeLibrary:
    monkeypatch.syspath_prepend(tmp_path)
    # Python keeps a package that it has imported, so each test needs a name of its own.
    test_name = "_".join(tmp_path.parts[-2:])
    package = "library_{}".format(test_name.replace("-", "_"))

    def make(  # noqa: WPS430 -- it needs the folder of the test
        bodies: dict[str, str],
        *,
        check: str = "True",
        type_check: str = "True",
        parent: str = "Base",
        labels: str = "",
    ) -> SchemaLibrary:
        for name, body in bodies.items():
            kind, _, schema = name.rpartition("/")
            type_folder = tmp_path / package / (kind or "note")
            folder = type_folder / schema / "v0001"
            folder.mkdir(parents=True)
            code = SCHEMA.format(
                package=package,
                kind=type_folder.name,
                parent=parent,
                labels=labels,
                body=indent(dedent(body), " " * 4),
            )
            (type_folder / "document_type.py").write_text(DOCUMENT_TYPE.format(check=type_check))
            (folder / "check.py").write_text(CHECK.format(check=check))
            (folder / "schema.py").write_text(code)
        return SchemaLibrary(package)

    return make
