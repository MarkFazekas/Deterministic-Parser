"""Reads the seller above the details: a name, and a paragraph with the address, the numbers and the contacts.

The paragraph is one text, "address, label: value, label: value", which is broken between any two words.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import LETTER
from deterministic_parser.schemas.invoice.alza.v0001 import codes, labels
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    LEFT,
    LINE,
    are_following,
    are_texts_from,
    are_wrapped,
    follows,
    is_text_from,
)
from deterministic_parser.schemas.invoice.alza.v0001.reader import Entry, Field, has_label

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader

ADDRESS = codes.convert(f".*{LETTER}.*")
NAME_LEFT = 75.5
NAME_TO_PARAGRAPH = (12.8, 13)
WIDTH = 554
# With the comma before it.
SOME_LABEL = r",\s[^:,0-9]{1,40}:(?=\s|$)"
BEFORE_LABEL = f"(?s)^.+?(?={SOME_LABEL})"
# In the order in which they are printed.
FIELDS = (
    Field(
        "seller_registration_number", labels.SELLER_REGISTRATION, codes.convert(codes.NUMBER), codes.USUAL_REGISTRATION
    ),
    Field("seller_tax_number", labels.SELLER_TAX, codes.convert(codes.NUMBER), codes.USUAL_TAX),
    Field("seller_vat_number", labels.SELLER_VAT, codes.convert(codes.NUMBER), codes.USUAL_VAT),
    Field("seller_website", labels.WEBSITE, codes.convert(codes.WEBSITE)),
    Field("seller_contact", labels.CONTACT, codes.convert(codes.CONTACT)),
    Field("seller_phone", labels.SELLER_PHONE, codes.convert(codes.PHONE), codes.USUAL_PHONE),
)


class Seller(NamedTuple):
    """The parts of the seller."""

    label: Text | None
    name: Text | None
    address: Text | None
    # Each label has the comma before it.
    details: Sequence[Entry]

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        if self.label:
            yield self.label
        for field, entry in zip(FIELDS, self.details, strict=False):
            if field.label not in labels.SHARED_LABELS:
                yield _drop_comma(entry.label)


NOBODY = Seller(None, None, None, ())


def find_seller(area: Text) -> Seller:
    """Finds the name and the parts of the paragraph, if there is one label for each field."""
    if not area:
        return NOBODY
    first, *others = area.lines
    label, name = first.cut_before(NAME_LEFT)
    is_name = not name or is_text_from(name, NAME_LEFT)
    if not is_name or not is_text_from(label, LEFT):
        return NOBODY
    # If something else is below the name, it may be the rest of it.
    if others and not _is_paragraph(first, others):
        return Seller(label, None, None, ())
    address, *entries = _split(area.leave_out(first))
    if len(entries) != len(FIELDS):
        return Seller(label, name, None, ())
    return Seller(label, name, address.printed, entries)


def read_seller(reader: Reader, seller: Seller) -> None:
    """Reads the seller."""
    if seller.label and reader.claim(seller.label, labels.SELLER) and seller.name:
        reader.read_name("seller_name", [seller.name])
    if seller.address and not has_label([seller.address], labels.CLEAR_LABELS):
        reader.document.data.read("seller_address", seller.address, convert=ADDRESS)
        labels.STATUS.warn_about_lines(reader.document, seller.address.lines)
    for field, entry in zip(FIELDS, seller.details, strict=False):
        label = _drop_comma(entry.label)
        if reader.read_entry(Entry(label, entry.printed), field):
            reader.document.fixed_text(entry.label, ",")


def _drop_comma(label: Text) -> Text:
    comma = label.search("^,")
    return label.leave_out(comma) if comma else label


def _is_paragraph(name: Text, lines: Lines) -> bool:
    if not follows(name, lines[0], NAME_TO_PARAGRAPH):
        return False
    are_near = are_texts_from(lines, LEFT) and are_following(lines, LINE)
    return are_near and are_wrapped(lines, WIDTH)


def _split(paragraph: Text) -> list[Entry]:
    """Splits the paragraph before each label. The first part is the address, which has none."""
    nothing = paragraph.pick(())
    entries = []
    label, rest = nothing, paragraph
    while following := rest.search(SOME_LABEL):
        printed = rest.search(BEFORE_LABEL) or nothing
        entries.append(Entry(label, printed))
        rest = rest.leave_out(printed).leave_out(following)
        label = following
    return [*entries, Entry(label, rest)]
