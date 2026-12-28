"""Recognises the statements by their title, in any language."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# In units of the font size of the title.
SAME_EDGE = 0.1
LARGEST_DISTANCE = 1
# The line below the title is smaller than this part of the title.
LARGEST_SUBTITLE = 0.6


class Heading(NamedTuple):
    """The title and the line below it."""

    title: Text
    currency: Text
    subtitle: Text


def check(first_page: Text) -> bool:
    """Looks for the title."""
    return find_heading(first_page) is not None


def find_heading(first_page: Text) -> Heading | None:
    """Finds the largest text of the page: it has a currency code, and a small line below it ends at the same edge."""
    title = max(first_page.cells, key=_get_size, default=None)
    if title is None:
        return None
    currency = _find_code(title)
    subtitle = _find_subtitle(first_page, title)
    return Heading(title, currency, subtitle) if currency and subtitle else None


def _get_size(cell: Text) -> float:
    return cell.size


def _find_code(title: Text) -> Text | None:
    """Finds the currency code, which is the first or the last word, if only one of them is a code."""
    ends = (title.search(r"^\S+(?=\s)"), title.search(r"(?<=\s)\S+$"))
    codes = [word for word in filter(None, ends) if word.text in CODES]
    return codes[0] if len(codes) == 1 else None


def _find_subtitle(first_page: Text, title: Text) -> Text | None:
    size = title.size
    top = title.bottom
    below = first_page.within(top=top, bottom=top + LARGEST_DISTANCE * size)
    for cell in below.cells:
        is_aligned = abs(cell.right - title.right) <= SAME_EDGE * size
        if is_aligned and cell.size <= LARGEST_SUBTITLE * size:
            return cell
    return None
