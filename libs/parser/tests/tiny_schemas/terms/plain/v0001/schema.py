"""Reads terms with a title, headings and paragraphs into Markdown."""

from deterministic_parser.schema import Document, Schema

from tiny_schemas.terms.document_type import Terms

HEADING_SIZE = 14
BULLET = "\N{BULLET}"


class PlainTerms(Terms):
    """The data of plain terms."""

    markdown: str


def read(document: Document) -> None:
    """Reads the headings and paragraphs of all pages into one text."""
    title, *lines = [line for page in document.pages for line in page.lines]
    document.data.read("title", title)
    headings = {line.text for line in lines if line.size >= HEADING_SIZE}
    document.data.read("markdown", *lines, convert=lambda text: write_markdown(text, headings))


def write_markdown(text: str, headings: set[str]) -> str:
    """Marks the headings and the items of lists."""
    lines = (f"## {line}" if line in headings else line for line in text.split("\n"))
    return "\n".join(line.replace(BULLET, "-") for line in lines)


SCHEMA = Schema(model=PlainTerms, read=read)
