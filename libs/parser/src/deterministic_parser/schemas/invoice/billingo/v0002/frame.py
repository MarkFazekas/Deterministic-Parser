"""Knows the places and sizes of the layout.

All lengths are in points. The layout has one paper and one scale, and letters with or without serifs, which differ in
some sizes. The originals and the samples have the same distances up to about a point.
"""

from typing import NamedTuple


class Design(NamedTuple):
    """The measures that depend on the letters."""

    # Of the title and of the number below it.
    title_size: float
    number_line: float
    address_size: float
    address_line: float
    # Of a number of the seller or the buyer.
    value_size: float


# In the order of the fields.
SANS = (15.6, 18, 9, 12, 8.4)
SERIF = (20.4, 21.8, 10.2, 13.8, 10.2)
DESIGNS = (Design(*SANS), Design(*SERIF))

TINY = 6
SMALL = 7.2
USUAL = 9
TITLE_LEFT = 36
LEFT = 38.4
SECOND_LEFT = 306.7
# From the top of one line to the top of the next.
LINE = 12
