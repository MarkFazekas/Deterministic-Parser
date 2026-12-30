"""Reads the rows at the left: the dates, the payment, the bank account and the original invoice of a credit note.

Every row has its place below the row of the kind, also if its value is empty. The places of the last rows tell a credit
note, whose original invoice stands where the bank account of an invoice does.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency
from deterministic_parser.schemas.invoice.alza.v0001 import codes, labels
from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, is_near, is_text_from
from deterministic_parser.schemas.invoice.alza.v0001.reader import Entry, Field

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader

    # By how far the row stands below the one of the kind. A row without a field is a heading.
    type Rows = Sequence[tuple[float, Field | None]]

VALUE_LEFT = 135
SAME_OFFSET = 1.2
NUMBER = codes.convert(codes.NUMBER)
REFERENCE = Field("reference_number", labels.REFERENCE, NUMBER, codes.USUAL_REFERENCE)
IBAN_NUMBER = codes.convert(codes.IBAN)
BIC_CODE = codes.convert(codes.BIC)
BIC = Field("bic", labels.BIC, BIC_CODE, codes.USUAL_BIC)
IBAN = Field("iban", labels.IBAN, IBAN_NUMBER, codes.USUAL_IBAN)
COMMON: Rows = (
    (12, Field("issue_date", labels.ISSUE_DATE, codes.parse_date)),
    (23.8, Field("supply_date", labels.SUPPLY_DATE, codes.parse_date)),
    (35.4, Field("due_date", labels.DUE_DATE, codes.parse_date)),
    (47.4, Field("received_date", labels.RECEIVED_DATE, codes.parse_date)),
    (59.1, Field("payment_method", labels.PAYMENT_METHOD)),
    (76.9, None),
)
BANK: Rows = (
    (91.1, Field("bank_name", labels.BANK_NAME)),
    (104.7, IBAN),
    (118.2, Field("account_currency", labels.ACCOUNT_CURRENCY, find_currency)),
    (131.8, BIC),
    (145.3, Field("bank_account", labels.ACCOUNT, codes.convert(codes.ACCOUNT))),
    (157.9, REFERENCE),
)
ORIGINAL: Rows = (
    (88.2, Field("original_invoice_number", labels.ORIGINAL_NUMBER, NUMBER, codes.USUAL_NUMBER)),
    (99.5, Field("original_invoice_date", labels.ORIGINAL_DATE, codes.parse_original_date)),
    (112.4, REFERENCE),
)
# A document without a bank account and an original invoice.
BARE: Rows = ((88.5, REFERENCE),)

DATES_BY_ORDER = (
    "The labels of the dates are not known. Their order tells which one is the date of issue, of supply, of the "
    "payment and of the receipt."
)


class Details(NamedTuple):
    """The rows that stand where they must; it is empty if one of them is missing."""

    rows: Sequence[tuple[Field | None, Entry]]
    has_original: bool

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        for field, entry in self.rows:
            if not field or field.label not in labels.SHARED_LABELS:
                yield entry.label


def split_row(line: Text) -> Entry:
    """Splits a row into its label and its value."""
    label, printed = line.cut_before(VALUE_LEFT)
    return Entry(label, printed)


def find_details(column: Text, top: float) -> Details:
    """Finds the rows below the one of the kind, whose top edge is given."""
    for last in (BANK, ORIGINAL, BARE):
        rows = (*COMMON, *last)
        entries = [_find_row(column, top + offset) for offset, _ in rows]
        found = [entry for entry in entries if entry]
        if len(found) == len(rows):
            fields = [field for _, field in rows]
            named = zip(fields, found, strict=True)
            return Details(list(named), has_original=last is ORIGINAL)
    return Details((), has_original=False)


def read_details(reader: Reader, details: Details) -> None:
    """Reads the rows. In an unknown language, only their order tells one date from another."""
    dates = []
    for field, entry in details.rows:
        if field is None:
            reader.claim(entry.label, labels.BANK)
            continue
        if reader.read_entry(entry, field):
            _warn_about_state(reader, field.label, entry.printed)
            dates += [entry.printed] if field.convert is codes.parse_date else []
    if reader.is_foreign and dates:
        reader.document.warn("dates_by_order", DATES_BY_ORDER, dates[0])


def _warn_about_state(reader: Reader, label: Label, printed: Text) -> None:
    """Warns about a word such as "cancelled" in the two free texts."""
    if label is labels.PAYMENT_METHOD:
        labels.STATUS.warn_about_method(reader.document, printed)
    elif label is labels.BANK_NAME:
        labels.STATUS.warn_about_lines(reader.document, [printed])


def _find_row(column: Text, top: float) -> Entry | None:
    lines = [line for line in column.lines if is_near(line.top, top, SAME_OFFSET)]
    if len(lines) != 1:
        return None
    entry = split_row(lines[0])
    has_right_value = not entry.printed or is_text_from(entry.printed, VALUE_LEFT)
    return entry if has_right_value and is_text_from(entry.label, LEFT) else None
