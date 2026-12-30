"""Reads the summary of all phone numbers, which repeats most of their amounts."""

from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.places import TABLE, make_columns
from deterministic_parser.schemas.invoice.yettel.v0001.records import add_up
from deterministic_parser.schemas.invoice.yettel.v0001.rows import make_header, missing
from deterministic_parser.schemas.invoice.yettel.v0001.values import parse_amount

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.places import Cells
    from deterministic_parser.schemas.invoice.yettel.v0001.records import Phone
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows

HEADER = make_header(
    2,
    {145: labels.MOBILE_NUMBER},
    {
        213: labels.TELECOM,
        285: labels.NON_TELECOM,
        330: labels.NET,
        380: labels.VAT,
        435: labels.TOTAL,
        515: labels.CHANGES_COLUMN,
        600: labels.TO_PAY,
    },
)
COLUMNS = make_columns(
    {"text": (145, TABLE)},
    {
        "telecom": (213, 202.9),
        "non_telecom": (278, 269.9),
        "net": (332, 323.8),
        "vat": (382, 373.2),
        "gross": (436, 426.6),
        "payment_changes": (516, 507.9),
        "payable": (600, 570),
    },
)
COLUMN_NAMES = tuple(column.name for column in COLUMNS[1:])
# The columns that stand nowhere else. The others repeat the sums of the phone number.
OWN = ("non_telecom", "payment_changes", "payable")


def read_summary(rows: Rows, phones: Sequence[Phone]) -> None:
    """Reads the row of each phone number and the total. Each amount must be the one that the other tables give."""
    rows.take_header(HEADER)
    for phone in phones:
        cells = rows.take_cells(COLUMNS, HEADER)
        rows.claims.require_repeated(cells["text"], phone.number)
        _check(cells, [phone])
        for name in OWN:
            phone.fields.read(name, cells[name], convert=parse_amount)
        _repeat(rows, [cells[column] for column in COLUMN_NAMES if column not in OWN])
    cells = rows.take_labelled(COLUMNS, labels.ALL_NUMBERS, HEADER)
    _check(cells, phones)
    _repeat(rows, [cells[column] for column in COLUMN_NAMES])


def _repeat(rows: Rows, amounts: Sequence[Text]) -> None:
    """Claims amounts that are the same as others."""
    for amount in amounts:
        rows.claims.repeat(amount, amount.text)


def _check(cells: Cells, phones: Sequence[Phone]) -> None:
    """Makes sure that the amounts of a row are those of some phone numbers together."""
    telecom = add_up([phone.telecom for phone in phones])
    changes = add_up([change for phone in phones for change in phone.changes])
    fees = add_up([phone.fees for phone in phones])
    expected = {
        "telecom": telecom.net,
        # The schema knows no other services, so a row with them is not read.
        "non_telecom": Decimal(0),
        "net": telecom.net,
        "vat": telecom.vat,
        "gross": telecom.gross,
        "payment_changes": changes.gross,
        "payable": fees.gross,
    }
    printed = {name: parse_amount(cells[name].text) for name in expected}
    if printed != expected:
        raise missing(cells.values())
