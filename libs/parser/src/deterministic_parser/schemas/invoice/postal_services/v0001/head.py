"""Reads the seller, the dates and numbers, and the three addresses of the buyer."""

from datetime import date
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.postal_services.v0001 import labels, values
from deterministic_parser.schemas.invoice.postal_services.v0001.frame import can_go_on, is_wrapped
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims, Convert
    from deterministic_parser.schemas.invoice.postal_services.v0001.sections import Head, Section, Sections

# The widths at which a text goes on at the next line.
SELLER_WIDTH = 265
BUYER_WIDTH = 271
DETAIL_WIDTH = 65
CODE_WIDTH = 65
# The town, the street and the postal code. The name stands above them.
ADDRESS_LINES = 3
PARTY_LINES = ADDRESS_LINES + 1


class Field(NamedTuple):
    """How a value is read, the width of its lines, and its usual form with the words for it."""

    name: str
    convert: Convert
    width: float
    form: str | None = None
    words: str = ""


PARTIES: Mapping[Label, tuple[str, float]] = MappingProxyType(
    {
        labels.SELLER: ("seller", SELLER_WIDTH),
        labels.MAILING: ("mailing", BUYER_WIDTH),
        labels.SITE: ("site", BUYER_WIDTH),
        labels.BUYER: ("buyer", BUYER_WIDTH),
    }
)
FIELDS: Mapping[Label, Field] = MappingProxyType(
    {
        labels.ACCOUNT: Field(
            "seller_account", values.parse_account, SELLER_WIDTH, values.DOMESTIC_ACCOUNT, "an account number"
        ),
        labels.SWIFT: Field("seller_swift", values.parse_swift, SELLER_WIDTH),
        labels.IBAN: Field("seller_iban", values.parse_iban, SELLER_WIDTH),
        labels.TAX_NUMBER: Field(
            "seller_tax_number", values.parse_document_number, SELLER_WIDTH, values.COMPANY_FORM, "a tax number"
        ),
        labels.GROUP_TAX_NUMBER: Field(
            "seller_group_tax_number", values.parse_document_number, SELLER_WIDTH, values.COMPANY_FORM, "a tax number"
        ),
        labels.EU_TAX_NUMBER: Field(
            "seller_eu_tax_number", values.parse_document_number, SELLER_WIDTH, values.EU_FORM, "an EU tax number"
        ),
        labels.ISSUE_DATE: Field("issue_date", values.parse_date, DETAIL_WIDTH),
        labels.SUPPLY_DATE: Field("supply_date", values.parse_date, DETAIL_WIDTH),
        labels.DUE_DATE: Field("due_date", values.parse_date, DETAIL_WIDTH),
        labels.PAYMENT_METHOD: Field("payment_method", values.parse_method, DETAIL_WIDTH),
        labels.CURRENCY: Field("currency", values.parse_currency, DETAIL_WIDTH),
        labels.ORDER_NUMBER: Field(
            "order_number", values.parse_document_number, DETAIL_WIDTH, values.DIGITS, "an order number"
        ),
        labels.AGREEMENT_NUMBER: Field(
            "agreement_number", values.parse_document_number, DETAIL_WIDTH, values.DIGITS, "an agreement number"
        ),
        labels.IDENTIFIER: Field("identifier", values.parse_code, DETAIL_WIDTH, values.LETTERS, "an identifier"),
        labels.CONTRACT_NUMBER: Field(
            "contract_number", values.parse_document_number, DETAIL_WIDTH, values.DIGITS, "a contract number"
        ),
        labels.BUYER_CODE: Field(
            "buyer_code", values.parse_document_number, CODE_WIDTH, values.DIGITS, "the code of a buyer"
        ),
        labels.BUYER_TAX_NUMBER: Field(
            "buyer_tax_number", values.parse_document_number, BUYER_WIDTH, values.COMPANY_FORM, "a tax number"
        ),
    }
)


def read_head(claims: Claims, head: Head) -> None:
    """Reads everything between the title and the items."""
    for sections in head:
        _read_sections(claims, sections)
    issued = claims.found.get("issue_date")
    due = claims.found.get("due_date")
    if isinstance(issued, date) and isinstance(due, date) and due < issued:
        claims.document.warn("dates_doubtful", f"The due date {due} is before the issue date {issued}.")


def _read_sections(claims: Claims, sections: Sections) -> None:
    for label, section in sections.items():
        party = PARTIES.get(label)
        if party:
            _read_party(claims, label, section)
        elif section.lines:
            _read_field(claims, label, section)


def _read_field(claims: Claims, label: Label, section: Section) -> None:
    """Reads a value in the form that it always has. A long one is broken over lines, without a gap."""
    field = FIELDS[label]
    printed = "\n".join(line.text for line in section.lines)
    is_right = field.convert(printed) is not None
    if not is_right or not is_wrapped(section.lines, field.width):
        return
    if not claims.label(section.title, label):
        return
    claims.read(field.name, *section.lines, convert=field.convert)
    if field.form:
        code = values.join(printed)
        first = section.lines[0]
        warn_about_form(claims.document, first, field.words, field.form, code)
    if label == labels.PAYMENT_METHOD:
        labels.STATUS.warn_about_method(claims.document, *section.lines)
    if label == labels.IBAN and not is_valid_iban(printed):
        message = f'"{printed}" is no valid IBAN, because its check digits are wrong.'
        claims.document.warn("invalid_iban", message, section.lines[0])


def _read_party(claims: Claims, label: Label, section: Section) -> None:
    """Reads a name and an address, if it is certain which lines belong to the name."""
    name, width = PARTIES[label]
    lines = section.lines
    # The label of the seller is always there.
    if not lines:
        claims.label(section.title, label)
        return
    count = _count_name_lines(lines, width)
    # A line such as "Fax:" is the label of something that the layout does not have.
    has_label = any(line.text.endswith(":") for line in lines)
    if count is None or has_label or not claims.label(section.title, label):
        return
    _read_lines(claims, f"{name}_name", lines[:count])
    _read_lines(claims, f"{name}_address", lines[count:])
    if count == 1 and _can_name_go_on(lines, width):
        message = f'"{lines[0].text}" fills its line, so check that the name does not go on at the next one.'
        claims.document.warn("name_doubtful", message, lines[0])
    if 0 < len(lines) - count < ADDRESS_LINES:
        message = f"The address of the {name} does not have the {ADDRESS_LINES} lines that the layout always has."
        claims.document.warn("part_missing", message, lines[-1])


def _count_name_lines(lines: Sequence[Text], width: float) -> int | None:
    """Counts the lines of the name, which can go on at the second line, or returns nothing if that is not certain."""
    # Below a name of one line, there are always as many lines.
    if len(lines) == PARTY_LINES or not _can_name_go_on(lines, width):
        return 1
    joints = [can_go_on(*pair, width) for pair in pairwise(lines)]
    # Every line that can go on does so only if there are as many as the usual ones do not explain.
    if sum(joints) != len(lines) - PARTY_LINES:
        return None
    return joints.index(False) + 1


def _can_name_go_on(lines: Sequence[Text], width: float) -> bool:
    pairs = pairwise(lines[:2])
    return any(can_go_on(*pair, width) for pair in pairs)


def _read_lines(claims: Claims, name: str, lines: Sequence[Text]) -> None:
    if lines and read_free_text(claims.document, name, lines, clear=labels.CLEAR_LABELS):
        claims.found[name] = "\n".join(line.text for line in lines)
        labels.STATUS.warn_about_lines(claims.document, lines)
