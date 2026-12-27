"""The library of schemas that the parser compares a PDF with."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SchemaLibrary:
    """The schemas one parse may use.

    The parse runs in a process of its own, so the schemas must be importable there: a module defines them, not a
    script or a function.
    """


SHIPPED_LIBRARY = SchemaLibrary()
