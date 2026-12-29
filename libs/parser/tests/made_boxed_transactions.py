"""Makes pages with the older design of Transaction Details, so that a test can change one thing in them."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, make_pdf
from made_transactions import PAGE_BREAK, SMALL_LINE, STATUS, USUAL, MadeTransaction, Pages

if TYPE_CHECKING:
    from made_transactions import Lines, MadeField, MadeItem

LEFT = 48.75
FIELD_COLUMNS = (48.75, 175, 301.25, 427.5)
FIELD_COUNT = len(FIELD_COLUMNS)
HEADER_COLUMNS = (54.75, 153.75, 252.75, 351.75)
CELL_COLUMNS = (55.25, 154.25, 253.25, 352.25)
CELL_LEFT = 55.25
HEADER_RIGHT = 537.75
CELL_RIGHT = 537.25
SMALL_LEFT = 51.25
SMALL = 8
HEADING = 10
# From the top of the last line of a part to that of the next one.
TO_NEXT_ROW = 22
ABOVE_HEADING = 19.5
BELOW_HEADING = 20.3
BELOW_TRACKING = 21
BELOW_TABLE = 23.5
TO_HEADER = 21.5
ROW = 16
# A row of a table has a smallest height, and grows with the lines of its longest cell.
CELL_LINE = 8


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeBoxedTransaction(MadeTransaction):
    """What a page shows. This design never prints the activities, the note, the memo and the texts below the amounts."""

    fields: tuple[MadeField, ...] = (
        ("Date", ("04 October 2031 at 3:07:08", "PM CET")),
        ("Transaction type", ("Checkout",)),
        ("Transaction ID", ("TEST0TRANSACTION1",)),
        (STATUS, ("Completed",)),
        ("Invoice ID", ("T-501",)),
    )
    # How many fields stand in front of the gross amount.
    gross_place: int = 3
    to_help: float = 15


def make_boxed_transaction(made: MadeBoxedTransaction) -> bytes:
    """Draws a page."""
    pages = Pages()
    _write_top(pages, made)
    space = _write_order(pages, made, _write_texts(pages, made))
    _write_rows(pages, made, space)
    _write_customer(pages, made)
    for extra in made.extra:
        pages.write_at(0, extra)
    for late in made.late_extra:
        pages.write_at(-1, late)
    # The top left corner of the page stays where it is.
    top = PAGE_HEIGHT * (1 - made.scale)
    matrix = b"%g 0 0 %g 0 %g cm " % (made.scale, made.scale, top)
    return make_pdf(*(matrix + drawing for drawing in pages.drawings))


def _write_top(pages: Pages, made: MadeBoxedTransaction) -> None:
    pages.top = 42.4
    pages.write(LEFT, made.page_title)
    if made.title:
        _write_heading(pages, made.title, 25.5)
    pages.top += 20.5
    _write_fields(pages, made)


def _write_texts(pages: Pages, made: MadeBoxedTransaction) -> float:
    """Writes the address and the hint about tracking, and returns the distance to the next heading."""
    if made.address:
        _write_heading(pages, made.address_heading, ABOVE_HEADING)
        _write_block(pages, made.address, BELOW_HEADING)
    if not made.tracking:
        return ABOVE_HEADING
    _write_heading(pages, "Tracking Information", ABOVE_HEADING)
    pages.write_block(made.tracking, 23.5, left=SMALL_LEFT, size=SMALL)
    return BELOW_TRACKING


def _write_heading(pages: Pages, text: str, distance: float) -> None:
    pages.write_heading(text, distance, left=LEFT, size=HEADING)


def _write_block(pages: Pages, lines: Lines, first: float) -> None:
    pages.write_block(lines, first, left=LEFT, size=USUAL)


def _write_fields(pages: Pages, made: MadeBoxedTransaction) -> None:
    """Writes the fields in rows, and goes to the lowest line."""
    fields = list(made.fields)
    fields.insert(made.gross_place, (made.gross_label, (made.gross,)))
    for start in range(0, len(fields), FIELD_COUNT):
        if start:
            pages.top += TO_NEXT_ROW
        _write_field_row(pages, fields[start : start + FIELD_COUNT])


def _write_field_row(pages: Pages, row: list[MadeField]) -> None:
    top = pages.top
    count = max(len(lines) for _, lines in row)
    for left, (label, lines) in zip(FIELD_COLUMNS, row, strict=False):
        pages.top = top
        pages.write(left, label)
        # The status stands a little higher than the others.
        pages.top -= label == STATUS
        for line in lines:
            pages.top += SMALL_LINE
            pages.write(left, line)
    pages.top = top + count * SMALL_LINE


def _write_order(pages: Pages, made: MadeBoxedTransaction, space: float) -> float:
    """Writes the items, if there are any, and returns the distance to the next heading."""
    if not made.items:
        return space
    _write_heading(pages, made.order_heading, space)
    pages.top += TO_HEADER
    _write_order_header(pages, made.order_header)
    label, total = made.order_total
    height = ROW
    for item in (*made.items, ((label,), (), "", "", total)):
        if item[0] and item[0][0].startswith(PAGE_BREAK):
            pages.go_on(PAGE_BREAK, 0)
            _write_order_header(pages, made.order_header)
            height = ROW
        line_count = max(map(len, item[:2]))
        own_height = max(ROW, CELL_LINE * line_count)
        pages.top += (height + own_height) / 2
        height = own_height
        _write_item(pages, item)
    return BELOW_TABLE


def _write_item(pages: Pages, item: MadeItem) -> None:
    item_id, name, *numbers, subtotal = item
    printed = tuple(line.removeprefix(PAGE_BREAK) for line in item_id)
    cells = (printed, name, *((number,) for number in numbers))
    for left, lines in zip(CELL_COLUMNS, cells, strict=True):
        pages.write_cell(left, lines)
    pages.write_ends((CELL_RIGHT,), (subtotal,))


def _write_order_header(pages: Pages, header: Lines) -> None:
    pages.write_starts(HEADER_COLUMNS, header[:-1])
    pages.write_ends((HEADER_RIGHT,), header[-1:])


def _write_rows(pages: Pages, made: MadeBoxedTransaction, space: float) -> None:
    _write_heading(pages, made.rows_heading, space)
    pages.top += TO_HEADER
    _write_rows_header(pages)
    for label, amount in made.rows:
        text = pages.go_on(label, ROW)
        if text != label:
            _write_rows_header(pages)
            pages.top += ROW
        pages.write(CELL_LEFT, text)
        pages.write_ends((CELL_RIGHT,), (amount,))


def _write_rows_header(pages: Pages) -> None:
    pages.write(HEADER_COLUMNS[0], "Item")
    pages.write_ends((HEADER_RIGHT,), ("Subtotal",))


def _write_customer(pages: Pages, made: MadeBoxedTransaction) -> None:
    if made.receiver:
        _write_heading(pages, "Customer details", BELOW_TABLE)
        _write_block(pages, (made.contact_label, *made.receiver), BELOW_HEADING)
    if made.receiver_status:
        _write_block(pages, (made.receiver_status,), SMALL_LINE)
    if made.help_text:
        pages.write(SMALL_LEFT, pages.go_on(made.help_text, made.to_help), SMALL)
