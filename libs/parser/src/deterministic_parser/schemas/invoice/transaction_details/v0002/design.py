"""The measures of this version."""

from types import MappingProxyType

from deterministic_parser.schemas.invoice.transaction_details import labels
from deterministic_parser.schemas.invoice.transaction_details.design import (
    Block,
    Design,
    FieldForms,
    Form,
    HelpForm,
    TableForm,
    TitleForm,
)

SMALL_SIZE = 8
TEXT_SIZE = 9
HEADING_SIZE = 10
ABOVE_HEADING = (18.7, 20.8)
TEXT = Block(TEXT_SIZE, first=(19.5, 21.2), end=ABOVE_HEADING)

USUAL_FORM = Form(TEXT_SIZE, first=(11.2, 12.9))
STATUS_FORM = Form(TEXT_SIZE, first=(9.7, 11.9))
# The gross amount is as large as the others here, and the texts of a row have the same height.
ROW_ENDS = ((21, 24), (18.7, 21.8))
LAST_COLUMN_SPACE = 13.5
FIELDS = FieldForms(
    # No page is known that has the others.
    labels=(labels.DATE, labels.TYPE, labels.TRANSACTION_ID, labels.STATUS, labels.INVOICE_ID),
    usual=USUAL_FORM,
    status=STATUS_FORM,
    gross=USUAL_FORM,
    space=LAST_COLUMN_SPACE,
    usual_ends=ROW_ENDS,
    ends=MappingProxyType({}),
    is_gross_last=False,
    needs_zone=False,
)

TITLE_LINE = 16.5
BELOW_PAGE_TITLE = (24.5, 27)
ABOVE_FIELDS = (19.5, 22)
TITLE = TitleForm(HEADING_SIZE, TITLE_LINE, BELOW_PAGE_TITLE, ABOVE_FIELDS)
# The texts of the hint and of the help start a little further to the right than the others.
SMALL_INDENT = 2.5
TRACKING_SPACE = 20.5
TO_TRACKING = (22.3, 24.9)
BELOW_TRACKING = (20, 22.8)
TRACKING = Block(SMALL_SIZE, TO_TRACKING, BELOW_TRACKING, SMALL_INDENT, TRACKING_SPACE)
TABLE_INDENT = 6.5
# From the text in the header to the right edge of the content.
TABLE_SPACE = 16
COLUMN_SPACE = 13.3
FIRST_ROW = (15.2, 18)
NEXT_ROW = (14.8, 17)
TABLES = TableForm(TABLE_INDENT, TABLE_SPACE, COLUMN_SPACE, FIRST_ROW, NEXT_ROW)
ABOVE_HELP = (14, 16.3)
HELP = HelpForm(SMALL_SIZE, SMALL_INDENT, TRACKING_SPACE, ABOVE_HELP, end=ABOVE_HEADING)

DESIGN = Design(
    heading_size=HEADING_SIZE,
    title=TITLE,
    fields=FIELDS,
    text=TEXT,
    tracking=TRACKING,
    tables=TABLES,
    help_box=HELP,
)
