"""Reads the buyer and the recipient, whose lines have no labels, apart from a tax number."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import are_wrapped, start_at
from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import CLEAR_LABELS, TAX_NUMBER

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines

BUYER_LEFT = 37.5
BUYER_WIDTH = 170
RECIPIENT_LEFT = 218.3
RECIPIENT_WIDTH = 136.4
# Behind the name, as in "Maple Ltd. (Tax ID 17)", and maybe on two lines.
BRACKET_LABEL = r"\((?:VAT\s+Number|Tax\s+ID):?"
IN_BRACKETS = rf"(?m){BRACKET_LABEL}\s+[^\s()]+\)$"
# It has a digit and no space, and is not a date.
TAX_CODE = re.compile(r"(?=.*[0-9])(?![0-9]+([./-])[0-9]+\1[0-9]+$)[A-Z0-9]+(?:[./-][A-Z0-9]+)*")


class _TaxNumber(NamedTuple):
    """The label and the number, together and apart."""

    everything: Text
    label: Text
    code: Text | None


class Party(NamedTuple):
    """A column with a name and an address."""

    name: str
    left: float
    # A line can be as long as this.
    width: float

    @property
    def right(self) -> float:
        """The right edge."""
        return self.left + self.width

    def read(self, document: Document, columns: Text, lines: Lines) -> None:
        """Reads the lines of the column, and the tax number in a field of its own."""
        if not start_at(lines, self.left):
            return
        block = columns.pick(lines)
        found = self._find_brackets(block, lines) or _find_line(document, lines)
        others = _leave_out(lines, found.everything) if found else lines
        # A second tax number stays in the address, which is then not read.
        is_read = read_free_text(document, self.name, others, clear=(*CLEAR_LABELS, TAX_NUMBER))
        if not is_read or found is None:
            return
        if document.data.read(f"{self.name}_tax_number", found.code, convert=_parse_code):
            document.label(found.label, TAX_NUMBER)

    def _find_brackets(self, block: Text, lines: Lines) -> _TaxNumber | None:
        everything = block.search(IN_BRACKETS)
        label = everything.search(BRACKET_LABEL) if everything else None
        if everything is None or label is None:
            return None
        broken = [line for line in lines if everything.top <= line.top < everything.bottom]
        found = _TaxNumber(everything, label, everything.leave_out(label))
        return found if are_wrapped(broken, self.width) else None


BUYER = Party("buyer", BUYER_LEFT, BUYER_WIDTH)
RECIPIENT = Party("ship_to", RECIPIENT_LEFT, RECIPIENT_WIDTH)


def _leave_out(lines: Lines, taken: Text) -> Lines:
    rests = [line.leave_out(taken) for line in lines]
    return [rest for rest in rests if rest]


def _find_line(document: Document, lines: Lines) -> _TaxNumber | None:
    """Finds the first line that starts with the label."""
    for line in lines:
        found = document.split_label(line, TAX_NUMBER)
        if found:
            return _TaxNumber(line, found.wording, found.rest)
    return None


def _parse_code(text: str) -> str | None:
    code = text.removesuffix(")")
    return code if TAX_CODE.fullmatch(code) else None
