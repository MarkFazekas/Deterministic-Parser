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

SMALL_SIZE = 7
STATUS_SIZE = 9
HEADING_SIZE = 12
TITLE_SIZE = 14
BELOW_HEADING = (22, 25.5)
ABOVE_HEADING = (14, 18)
TEXT = Block(SMALL_SIZE, first=BELOW_HEADING, end=ABOVE_HEADING)
# An earlier design prints it in the font of the headings, whose top is nearer to them. The browser also rounds the
# distance to half a point, so it is 21.94 or 22.44 there, and more in the other font.
TRACKING = TEXT._replace(first=(21.9, 25.5))

STATUS_INDENT = 1.5
STATUS_LINE = 16.5
USUAL_FORM = Form(SMALL_SIZE, first=(9.4, 12.8))
STATUS_FORM = Form(STATUS_SIZE, first=(9.4, 14), indent=STATUS_INDENT, line=STATUS_LINE)
GROSS_FORM = Form(HEADING_SIZE, first=(9.4, 17))
SMALL_ENDS = ((27, 31), ABOVE_HEADING)
STATUS_ENDS = ((27, 35), (20, 25))
GROSS_ENDS = ((27, 35), (14, 26))
FIELDS = FieldForms(
    labels=labels.FIELDS,
    usual=USUAL_FORM,
    status=STATUS_FORM,
    gross=GROSS_FORM,
    space=0,
    usual_ends=SMALL_ENDS,
    ends=MappingProxyType({STATUS_SIZE: STATUS_ENDS, HEADING_SIZE: GROSS_ENDS}),
    is_gross_last=True,
    needs_zone=True,
)

TITLE_LINE = 18
BELOW_PAGE_TITLE = (14, 25)
ABOVE_FIELDS = (22, 39)
TITLE = TitleForm(TITLE_SIZE, TITLE_LINE, BELOW_PAGE_TITLE, ABOVE_FIELDS)
FIRST_ROW = (15.5, 18.5)
NEXT_ROW = (15, 17.3)
COLUMN_SPACE = 4
TABLES = TableForm(0, 0, COLUMN_SPACE, FIRST_ROW, NEXT_ROW)
HELP_INDENT = 8.5
HELP_SPACE = 18
ABOVE_HELP = (18, 23)
BELOW_HELP = (22, 27.5)
HELP = HelpForm(SMALL_SIZE, HELP_INDENT, HELP_SPACE, above=ABOVE_HELP, end=BELOW_HELP)

DESIGN = Design(
    heading_size=HEADING_SIZE,
    title=TITLE,
    fields=FIELDS,
    text=TEXT,
    tracking=TRACKING,
    tables=TABLES,
    help_box=HELP,
)
