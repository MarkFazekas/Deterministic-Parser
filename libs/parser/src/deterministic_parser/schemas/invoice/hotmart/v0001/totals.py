"""Reads the four rows below the table: the subtotal, the tax, a fee and the total."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.hotmart.v0001 import labels
from deterministic_parser.schemas.invoice.hotmart.v0001.amounts import find_style, join_number, parse_percentage
from deterministic_parser.schemas.invoice.hotmart.v0001.total_rows import ROW_COUNT, find_total_rows
from deterministic_parser.schemas.sums import Sums

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.amounts import Style
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.hotmart.v0001.total_rows import Row
    from deterministic_parser.schemas.sums import ItemAmounts

FEE = "fee"
ROW_NAMES = ("subtotal", "tax", FEE, "total")
# In the order of the rows. The third row is one of two.
KNOWN_LABELS = (
    (("subtotal", labels.SUBTOTAL),),
    (("tax", labels.TAX),),
    (("installment_fee", labels.INSTALLMENT_FEE), ("interest", labels.INTEREST)),
    (("total", labels.TOTAL),),
)
AMOUNT_WIDTH = 92.4
# A label such as "VAT Total (8.25%) *", whose asterisk refers to a note.
TAX_LABEL = r"^[^()*]+(?=\s\([^()]*%\)(\s\*)?$)"
RATE = r"(?<=\()[^()]*%(?=\)(\s\*)?$)"
MARKS = ((r"\((?=[^()]*%\)(\s\*)?$)", "("), (r"\)(?=(\s\*)?$)", ")"))
ASTERISK = r"(?<=\)\s)\*$"


class Totals(NamedTuple):
    """The four rows, with their amounts, the rate of the tax, and how amounts are printed."""

    rows: Sequence[Row]
    amounts: dict[str, Decimal]
    rate: Decimal
    style: Style

    @property
    def label_texts(self) -> list[Text]:
        """The labels without the rate of the tax."""
        texts = [row.label for row in self.rows]
        return [text.search(TAX_LABEL) or text for text in texts]

    @property
    def last_line(self) -> Text:
        """The last line of the total."""
        return self.rows[-1].lines[-1]

    @property
    def line_count(self) -> int:
        """The number of all lines."""
        return sum(len(row.lines) for row in self.rows)

    @property
    def tax_label(self) -> Text:
        """The label of the tax with its rate."""
        return self.rows[1].label

    @property
    def asterisk(self) -> Text | None:
        """The mark that refers to the note."""
        return self.tax_label.search(ASTERISK)

    def find_mistakes(self, items: Sequence[ItemAmounts]) -> list[str]:
        """Describes the amounts that do not add up."""
        sums = Sums(items, self.amounts["total"], self.style.decimals)
        amounts = {**self.amounts, "tax_rate": self.rate, "shipping": self.amounts[FEE]}
        return [*sums.find_item_mistakes(), *sums.find_mistakes(amounts)]


def find_totals(frame: Frame, above: Text, lines: Sequence[Text]) -> Totals:
    """Finds the rows. Another number of rows, or an amount that is not clear, is not certain."""
    totals = _understand(frame, find_total_rows(frame, above, lines))
    if totals is None:
        message = "The totals are not as expected"
        raise SchemaError(message)
    return totals


def read_totals(document: Document, totals: Totals, items: Sequence[ItemAmounts]) -> None:
    """Reads the rows, and warns if the amounts do not add up."""
    mistakes = totals.find_mistakes(items)
    if mistakes and totals.line_count > ROW_COUNT:
        # Only the sums can tell whether the lines of a long amount belong together.
        return
    texts = totals.label_texts
    for place, known in enumerate(KNOWN_LABELS):
        amount = totals.amounts[ROW_NAMES[place]]
        for name, label in known:
            if document.label(texts[place], label):
                _read_amount(document, name, totals.rows[place], amount)
    _read_rate(document, totals.tax_label)
    derive_currency(document, totals.style.symbol, totals.last_line.page)
    for mistake in mistakes:
        document.warn("amounts_do_not_add_up", mistake)


def _understand(frame: Frame, rows: Sequence[Row]) -> Totals | None:
    if len(rows) != ROW_COUNT:
        return None
    texts = [join_number(frame, row.lines, AMOUNT_WIDTH) for row in rows]
    style = find_style(texts[-1])
    printed_rate = rows[1].label.search(RATE)
    rate = parse_percentage(printed_rate.text) if printed_rate else None
    if style is None or rate is None:
        return None
    amounts = {}
    for name, text in zip(ROW_NAMES, texts, strict=True):
        amount = style.parse_rounded(text)
        if amount is not None:
            amounts[name] = amount
    if len(amounts) != ROW_COUNT:
        return None
    return Totals(rows, amounts, rate, style)


def _read_amount(document: Document, name: str, row: Row, amount: Decimal) -> None:
    document.data.read(name, *row.lines, convert=lambda _: amount)


def _read_rate(document: Document, label: Text) -> None:
    document.data.read("tax_rate", label.search(RATE), convert=parse_percentage)
    for pattern, mark in MARKS:
        found = label.search(pattern)
        if found:
            document.fixed_text(found, mark)
