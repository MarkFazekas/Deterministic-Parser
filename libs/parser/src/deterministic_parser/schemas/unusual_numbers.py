"""Warns about numbers that are read although they may be something else than they seem.

A digit or a word that touches a number becomes a part of it. Only its usual form shows that.
"""

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text

# The number of a document or an order. It ends with digits, so a word that touches the end is noticed.
CODE_FORM = "(?:[0-9A-Z]+[/-])*[A-Z]*[0-9]+"
# "1.000" is one with three decimals here, and a thousand in other countries. "1,000" is the opposite.
AMBIGUOUS = re.compile("-?[1-9][0-9]{0,2}[.,][0-9]{3}")


def warn_about_form(document: Document, place: Text, role: str, form: str = CODE_FORM, printed: str = "") -> None:
    """Warns about a number in another form than usual, which is `printed` if it is not the whole text at its place."""
    number = printed or place.text
    if not re.fullmatch(form, number):
        message = f'"{number}" does not have the usual form of {role}, so check that nothing touches it.'
        document.warn("unusual_number", message, place)


def warn_about_quantity(document: Document, quantity: Text) -> None:
    """Warns about the quantity of an item whose amount is zero, if it could be a thousand times as much, or as little."""
    if AMBIGUOUS.fullmatch(quantity.text):
        message = (
            f'"{quantity.text}" is read with a decimal point. The amount of the item is zero, so it proves nothing.'
        )
        document.warn("ambiguous_number", message, quantity)
