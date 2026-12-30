"""Reads the table, whose numbers are already understood."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import understand_sums
from deterministic_parser.schemas.invoice.netfone.v0001.claims import resembles_label
from deterministic_parser.schemas.invoice.netfone.v0001.labels import COLUMNS, CONTRACT, PHONE_NUMBER, STATUS, SUBTOTAL
from deterministic_parser.schemas.invoice.netfone.v0001.values import parse_amount, parse_exact, parse_rate

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Fields, Label, Text
    from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import ItemNumbers
    from deterministic_parser.schemas.invoice.netfone.v0001.body import Headers
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.netfone.v0001.sections import PlacedItem, Section, Subtotal, Table

SUMS = ("net", "vat", "gross")


class TableReader:
    """Reads the sections first, because an item gets only the numbers of those that are read."""

    def __init__(self, claims: Claims) -> None:
        """Starts without any section."""
        self._claims = claims
        self._fields = claims.document.data
        self._numbers: dict[int, str] = {}
        self._groups: set[Text] = set()

    def read(self, headers: Headers, table: Table, numbers: Sequence[ItemNumbers | None]) -> None:
        """Reads everything, or nothing if a label in the header is not known."""
        if not self._claims.label_all(headers.labels, COLUMNS):
            return
        for contract in table.contracts:
            self._read_section(contract, "contracts", CONTRACT)
        for phone in table.phones:
            self._read_section(phone, "phone_numbers", PHONE_NUMBER)
        for item, understood in zip(table.items, numbers, strict=True):
            if understood and not any(map(resembles_label, item.row.names)):
                self._read_item(item, understood)

    def _read_section(self, section: Section, name: str, label: Label) -> None:
        """Reads the number and the subtotals, if both have the same number and a known label."""
        heading, subtotal = section.heading, section.subtotal
        if subtotal is None or understand_sums(subtotal.amounts) is None:
            return
        if not self._claim_labels(heading.label, subtotal, label):
            return
        fields = self._fields.add_row(name)
        self._derive(fields, "contract_number", section.contract)
        number = fields.read("number", heading.number)
        self._numbers[id(section)] = number or ""
        if heading.name:
            fields.read("name", heading.name)
            STATUS.warn_about_lines(self._claims.document, [heading.name])
        self._claims.document.fixed_text(subtotal.number, subtotal.number.text)
        _read_sums(fields, subtotal.amounts)

    def _claim_labels(self, printed: Text, subtotal: Subtotal, label: Label) -> bool:
        """Claims the label of a section, the one in its subtotal, which only a contract has, and the word there."""
        texts = [printed, subtotal.word]
        labels = [label, SUBTOTAL]
        if subtotal.label:
            texts.append(subtotal.label)
            labels.append(label)
        return self._claims.label_all(texts, labels)

    def _read_item(self, item: PlacedItem, numbers: ItemNumbers) -> None:
        fields = self._fields.add_row("items")
        self._derive(fields, "contract_number", item.contract)
        self._derive(fields, "phone_number", item.phone)
        self._read_group(fields, item)
        rate, _, unit_price, *amounts = item.row.cells
        fields.read("description", *item.row.names)
        STATUS.warn_about_items(self._claims.document, item.row.names)
        fields.read("vat_rate", rate, convert=parse_rate)
        self._read_quantity(fields, numbers)
        fields.read("unit_price", unit_price, convert=parse_exact)
        _read_sums(fields, amounts)

    def _read_group(self, fields: Fields, item: PlacedItem) -> None:
        """Reads the group. Every item of a phone number has one, so a heading is lost if there is none."""
        if item.group and self._claim_group(item.group):
            fields.derive("group", item.group.text)
        elif item.phone and not item.group:
            name = item.row.name
            message = f'No group stands above "{name.text}", although every item of a phone number has one.'
            self._claims.document.warn("group_missing", message, name)

    def _read_quantity(self, fields: Fields, numbers: ItemNumbers) -> None:
        number, unit, is_duration = numbers.quantity
        if is_duration:
            fields.read("duration", number)
        else:
            fields.read("quantity", number, convert=parse_exact)
        if unit:
            fields.read("unit", unit)
            STATUS.warn_about_sentences(self._claims.document, [unit])

    def _derive(self, fields: Fields, name: str, section: Section | None) -> None:
        """Stores the number of a section that is read, which its heading and its subtotal prove."""
        number = self._numbers.get(id(section))
        if number:
            fields.derive(name, number)

    def _claim_group(self, group: Text) -> bool:
        """Claims a group with its first item. One that is the same as a label stays a leftover."""
        if resembles_label(group):
            return False
        if group not in self._groups:
            self._groups.add(group)
            self._claims.document.fixed_text(group, group.text)
            STATUS.warn_about_lines(self._claims.document, [group])
        return True


def _read_sums(fields: Fields, cells: Sequence[Text]) -> None:
    for name, cell in zip(SUMS, cells, strict=True):
        fields.read(name, cell, convert=parse_amount)
