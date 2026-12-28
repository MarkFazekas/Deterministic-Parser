"""Makes small schema libraries, so that a test can show its schema next to what it expects."""

from textwrap import dedent, indent
from typing import TYPE_CHECKING, Protocol

import pytest
from deterministic_parser import SchemaLibrary

if TYPE_CHECKING:
    from pathlib import Path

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
