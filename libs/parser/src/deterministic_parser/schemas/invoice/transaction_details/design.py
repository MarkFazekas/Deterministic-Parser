"""Says in what the versions of the page differ: sizes, edges and distances.

Each version prints the same parts, so all of them share their code, and a version states its measures as a `Design`.
All lengths are in points at the usual scale, and all distances are from the top of one line to that of the next one.
"""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Label

# The smallest and the largest distance.
Range = tuple[float, float]

SMALL_LINE = 12


class Block(NamedTuple):
    """How a text with one or more lines is printed below its heading."""

    size: float
    # From the heading to the first line, and from the last line to the next heading.
    first: Range
    end: Range
    # From the edges of the content, at the left and at the right.
    indent: float = 0
    space: float = 0


class Form(NamedTuple):
    """How the value of a field is printed below its label."""

    size: float
    first: Range
    indent: float = 0
    line: float = SMALL_LINE


class FieldForms(NamedTuple):
    """How the fields at the top are printed."""

    # Those that the version has, in the order in which they are printed. The gross amount has a place of its own.
    labels: tuple[Label, ...]
    usual: Form
    status: Form
    gross: Form
    # Between the last column and the right edge of the content.
    space: float
    # From the last line of a row to the next row, and to the first heading. Lines of some sizes have other distances.
    usual_ends: tuple[Range, Range]
    ends: Mapping[int, tuple[Range, Range]]
    # Whether the gross amount is always the last one of its row.
    is_gross_last: bool
    # Whether the time always has its zone.
    needs_zone: bool


class HelpForm(NamedTuple):
    """How the box with the help is printed. It ends before the right edge of the page."""

    size: float
    indent: float
    space: float
    # From the line above it.
    above: Range
    # From its last line to the next heading.
    end: Range


class TitleForm(NamedTuple):
    """How the title is printed, between the title of the page and the fields."""

    size: float
    line: float
    first: Range
    end: Range


class TableForm(NamedTuple):
    """Where the texts in the tables are."""

    # Between the edges of the content and the texts.
    indent: float
    space: float
    # This space stays free at the right of a column. It is a little more than in any document.
    column_space: float
    # In the details of the amount: from the header to the first row, and from there to the next one.
    first_row: Range
    next_row: Range


class Design(NamedTuple):
    """The measures of a version."""

    heading_size: float
    title: TitleForm
    fields: FieldForms
    # An address, for example.
    text: Block
    # The hint about tracking numbers.
    tracking: Block
    tables: TableForm
    help_box: HelpForm
