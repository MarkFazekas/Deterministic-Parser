"""Reads terms with a title, headings and paragraphs into Markdown."""

from functools import partial
from operator import add

from deterministic_parser.schema import Document, Schema

from tiny_schemas.terms.document_type import Terms

BULLET = "\N{BULLET}"


class PlainTerms(Terms):
    """The data of plain terms."""

    markdown: str


def read(document: Document) -> None:
    """Reads the headings and paragraphs of all pages into one text."""
    title, *lines = [line for page in document.pages for line in page.lines]
    document.data.read("title", title)
    normal_size = min(line.size for line in lines)
    headings = {line.text for line in lines if line.size > normal_size}
    document.data.read("markdown", *lines, convert=partial(write_markdown, headings))


def write_markdown(headings: set[str], text: str) -> str:
    """Marks the headings and the items of lists."""
    lines = text.replace(BULLET, "-").split("\n")
    marks = ("## " if line in headings else "" for line in lines)
    return "\n".join(map(add, marks, lines, strict=True))


SCHEMA = Schema(model=PlainTerms, read=read)
