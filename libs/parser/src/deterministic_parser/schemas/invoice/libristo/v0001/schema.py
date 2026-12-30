"""Reads the invoices and orders of a book shop, in any language.

From top to bottom: the title and the number, the seller, the buyer and the delivery address, a line for those who pack
the goods, the table, and for an invoice a VAT summary in another currency beside the total, the paid amount and the
exchange rate.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the place,
the forms of the values and the sums must tell what each text is.

The bars of the barcode are drawings, which a schema does not see.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.libristo.v0001.advertisement import read_advertisement
from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims
from deterministic_parser.schemas.invoice.libristo.v0001.foot import read_feet
from deterministic_parser.schemas.invoice.libristo.v0001.frame import find_thanks
from deterministic_parser.schemas.invoice.libristo.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.libristo.v0001.missing import warn_about_missing
from deterministic_parser.schemas.invoice.libristo.v0001.model import LibristoData
from deterministic_parser.schemas.invoice.libristo.v0001.packing import read_packing
from deterministic_parser.schemas.invoice.libristo.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.libristo.v0001.read_table import read_table
from deterministic_parser.schemas.invoice.libristo.v0001.read_top import read_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all parts first, because their labels together tell whether the language is known."""
    if not all(map(find_thanks, document.pages)):
        message = "A page has no sentence at the bottom"
        raise SchemaError(message)
    parts = find_parts(document.pages)
    claims = Claims(document, parts.list_labels())
    kind = read_top(claims, parts.top)
    buyer = parts.top.buyer
    if buyer:
        read_advertisement(claims, document.pages[0], buyer.delivery_label, parts.end)
    if parts.packing:
        read_packing(claims, parts.packing)
    if parts.closing:
        read_table(claims, parts.rows, parts.closing)
        claims.read_note("tax_note", parts.closing.note)
    read_feet(claims, document.pages)
    warn_about_missing(claims, kind)


SCHEMA = Schema(model=LibristoData, read=read, labels=LABELS)
