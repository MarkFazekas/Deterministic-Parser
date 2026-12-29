"""Reads the details of the amount, in which a row can be missing."""

import re
from functools import partial
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details import cells, labels
from deterministic_parser.schemas.invoice.transaction_details.frame import SAME_SIZE, USUAL_SIZE
from deterministic_parser.schemas.invoice.transaction_details.texts import squash

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.amounts import Currency
    from deterministic_parser.schemas.invoice.transaction_details.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section, Sheet

    Parse = Callable[[str], Decimal | None]

SERVICE = "service_amount"
FEE = "transaction_fee"
NET = "net_amount"
# The name of the payment provider stands in front of it, which has only letters and a few signs.
FEE_LABEL = re.compile(r"(?:[^\W\d_](?:[^\W\d_]|[ .&'-])*\s)?Transaction Fee")
ROWS: Mapping[Label, str] = MappingProxyType(
    {
        labels.PURCHASE_TOTAL: "purchase_total",
        labels.SALES_TAX_ROW: "sales_tax",
        labels.SHIPPING_ROW: "shipping_amount",
        labels.HANDLING_ROW: "handling_amount",
        labels.INSURANCE_ROW: "insurance_amount",
        labels.DISCOUNT_ROW: "discount",
        labels.GROSS_ROW: "gross_amount_in_details",
        labels.NET_ROW: NET,
    },
)
# In the order in which they are printed.
ORDER = (
    SERVICE,
    "purchase_total",
    "sales_tax",
    "shipping_amount",
    "handling_amount",
    "insurance_amount",
    "discount",
    "gross_amount_in_details",
    FEE,
    NET,
)
BELOW_SERVICE = frozenset((FEE, NET))


class Totals:
    """Reads the rows, and keeps the amounts to check whether they add up."""

    def __init__(self, sheet: Sheet, currency: Currency, parse_purchase: Parse, service: str = "") -> None:
        """Takes the text of the note, if the page can have one. Without an order, the first row has it as its name."""
        self.amounts: dict[str, Decimal] = {}
        # Below it stand the other texts of the section.
        self.last_row: Text | None = None
        self._document = sheet.document
        self._frame = sheet.frame
        self._service = service
        self._parse_paid = currency.parse_paid
        self._parse_others: Mapping[str, Parse] = {
            "purchase_total": parse_purchase,
            "discount": currency.parse_positive,
            FEE: currency.parse,
        }

    def read(self, section: Section) -> Lines:
        """Reads the rows in their order, and returns the lines of the section that are no rows."""
        rows = [line for line in section.lines if self._is_row(line)]
        table = cells.find_table(self._document, rows, labels.AMOUNT_COLUMNS)
        if table:
            self._document.label(section.heading, labels.AMOUNTS)
            tables = self._frame.design.tables
            distances = tables.first_row
            above = [table.header[0]]
            for page in table.pages:
                above.extend(page)
            for before, row in pairwise(above):
                if self._frame.precedes(before, row, distances):
                    self._read_row(row)
                distances = tables.next_row
            self.last_row = above[-1]
        return [line for line in section.lines if line not in rows]

    def _is_row(self, line: Text) -> bool:
        size = USUAL_SIZE * self._frame.unit
        return self._frame.is_near(line.size, size, SAME_SIZE)

    def _read_row(self, row: Text) -> None:
        label, *amounts = row.cells
        edges = self._frame.table
        is_label = cells.is_cell(self._frame, [label], edges.left)
        if len(amounts) != 1 or not is_label:
            return
        name = self._find_name(label)
        parse = self._parse_others.get(name, self._parse_paid)
        amount = parse(amounts[0].text)
        is_amount = cells.is_amount(self._frame, amounts[0], edges.right)
        if amount is None or not is_amount or not self._can_follow(name):
            return
        if name == SERVICE:
            self._document.data.read("service", label)
        elif name == FEE:
            self._document.data.read("fee_name", label)
        else:
            self._claim_label(label)
        self._document.data.read(name, amounts[0], convert=parse)
        self.amounts[name] = amount

    def _find_name(self, label: Text) -> str:
        """Returns the field of a row, or nothing for an unknown one."""
        for row, name in ROWS.items():
            if row.is_known(label.text):
                return name
        if _is_fee(label):
            return FEE
        if self._service and squash(label.text) == self._service:
            return SERVICE
        return ""

    def _can_follow(self, name: str) -> bool:
        """Tells whether a row is known and can stand below those that are read already."""
        if name not in ORDER or (SERVICE in self.amounts and name not in BELOW_SERVICE):
            return False
        place = ORDER.index(name)
        return all(ORDER.index(above) < place for above in self.amounts)

    def _claim_label(self, text: Text) -> None:
        for label in ROWS:
            if label.is_known(text.text):
                self._document.label(text, label)


def _is_fee(label: Text) -> bool:
    """Tells whether a row is the fee, and has nothing but a name in front of it."""
    text = label.text
    if FEE_LABEL.fullmatch(text) is None or labels.tells_of_return(text):
        return False
    has_known = partial(label.find_words, any_case=True)
    return not any(map(has_known, labels.LABELS))
