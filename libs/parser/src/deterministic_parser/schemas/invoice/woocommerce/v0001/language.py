"""Decides which labels are read by their place because they are in a language that the schema does not know.

A document of this layout can mix languages: the shop, its theme and the plug-in for the invoices are translated apart
from each other. So its labels are looked at in three groups, each of which has one language: the number and the date of
the invoice; the rest of the template; and the totals. An unknown wording is read by its place only if

- the document proves that it has another language: a date has a month that is not English,
- no label of its group is known, because beside a known one an unknown wording means something else,
- and, for the number and the date of the invoice, no label of the whole document is known.

The template and the totals also need amounts that prove what the prices and the totals are, see `schema.py`.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.woocommerce.v0001.dates import is_foreign_date
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import INVOICE_LABELS

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.table import Table
    from deterministic_parser.schemas.invoice.woocommerce.v0001.top import Detail, Top


class Language(NamedTuple):
    """Tells for each group of labels whether the place is enough."""

    invoice: bool = False
    template: bool = False
    totals: bool = False


def find_language(document: Document, top: Top, table: Table, *, adds_up: bool) -> Language:
    """Looks at all labels of the document."""
    if not adds_up or not _has_foreign_date(top.details):
        return Language()
    labels = [detail.label for detail in top.details]
    known = list(filter(_is_of_the_invoice, labels))
    # If the first two are not known either, they are here, and all five have to be there, as `details.py` checks.
    others = [label for label in labels if label not in known]
    template = [top.title, *others]
    template += table.headers[0].cells
    totals = [total.label for total in table.totals]
    labelled = [*known, *template, *totals]
    everything = [*labelled, *top.seller, *top.buyer]
    is_unknown = _is_unknown(document, template)
    return Language(
        invoice=is_unknown and document.is_foreign(everything),
        template=is_unknown,
        totals=_is_unknown(document, totals),
    )


def _is_of_the_invoice(text: Text) -> bool:
    return any(label.is_known(text.text) for label in INVOICE_LABELS)


def _has_foreign_date(details: Iterable[Detail]) -> bool:
    printed = [detail.lines[0].text for detail in details]
    return any(is_foreign_date(text, printed) for text in printed)


def _is_unknown(document: Document, texts: Sequence[Text]) -> bool:
    """Tells whether no text is a known label, not even one that other languages have too, such as "Total".

    A text with a digit is more than a label.
    """
    wordings = [text.text for text in texts]
    has_digits = any(text.search("[0-9]") for text in texts)
    for label in document.labels:
        if any(map(label.resembles, wordings)):
            return False
    return not has_digits and document.is_foreign(texts)
