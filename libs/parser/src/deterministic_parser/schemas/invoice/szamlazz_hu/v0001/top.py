"""Finds what stands above the coloured rule and directly below it, and reads the seller and its bank.

There are a logo, the seller, its bank, the title, and below the rule a sentence and the number of the document. Every
page repeats them.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.check import is_title
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import ACCOUNT as ACCOUNT_FORM
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import (
    CERTAIN_TAX_NUMBER,
    TAX_NUMBERS,
    USUAL_TAX_NUMBER,
    is_usual_account,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import PHONE as PHONE_FORM
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    LEFT,
    LINE,
    RIGHT,
    ends_at,
    follows,
    is_near,
    is_single_block,
    is_text,
    starts_at,
    take_block,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import (
    ACCOUNT,
    BANK_NAME,
    CLEAR_LABELS,
    PHONE,
    STATUS,
    TAX_NUMBER,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Form, find_some_label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader

SELLER_LEFT = 160.5
SELLER_WIDTH = 227.6
SELLER_MIDDLE = 76
# How far the middle can be from there. Blocks with long words reach further down.
BLOCK_ROOM = 15
LINE_ROOM = 4
BANK_LEFT = 393.2
BANK_WIDTH = RIGHT - BANK_LEFT
LOGO_SIZE = 56.7
TITLE_LINE = 24.7
# Inside a block, and on the first of several pages, where the layout stretches the distances.
DISTANCES = (LINE, 14.4)
TITLE_TO_NUMBER = (32.6, 37.4)
# From the number to the first text of the next part on a later page.
NUMBER_TO_BODY = 56.1
TITLE_TO_BODY = 88.7

PHONE_ENTRY = Form(PHONE, PHONE_FORM, SELLER_WIDTH)
TAX_ENTRY = Form(TAX_NUMBER, TAX_NUMBERS, SELLER_WIDTH, certain=CERTAIN_TAX_NUMBER)
ACCOUNT_ENTRY = Form(ACCOUNT, ACCOUNT_FORM, BANK_WIDTH)
# The codes of the bank can stand behind its name.
BANK_ENTRY = Form(BANK_NAME, r"(?=.*[^\W\d_])(?i:[^:]|(?:swift|bic|iban):)+", BANK_WIDTH)
# Some sellers write the tax number into the address too.
USUAL = Usual(labels=(TAX_NUMBER,))


class Top(NamedTuple):
    """The parts at the top of a page."""

    logo: Lines
    seller: Lines
    bank: Lines
    title: Lines
    # The line below the rule, and for a long number the ones below it.
    sentence: Lines
    number: Lines

    @property
    def bottom(self) -> float:
        """Where the next part can start."""
        lines = (*self.title, *self.sentence, *self.number)
        return max(line.bottom for line in lines)

    @property
    def body_start(self) -> float:
        """Where the next part starts on a later page."""
        if self.number:
            return self.number[-1].top + NUMBER_TO_BODY
        return self.title[-1].top + TITLE_TO_BODY


def find_top(body: Text) -> Top | None:
    """Finds the parts around the title, if the page has one."""
    titles = take_block([line for line in body.lines if is_title(line)], TITLE_LINE)
    if not titles:
        return None
    above = body.within(bottom=titles[0].top)
    left, bank = above.cut_before(BANK_LEFT)
    logo, seller = left.cut_before(SELLER_LEFT)
    below = body.within(top=titles[-1].bottom).lines
    sentence, number = _find_number(titles[-1], below)
    return Top(logo.lines, seller.lines, bank.lines, titles, sentence, number)


def read_seller(reader: Reader, top: Top) -> None:
    """Reads the name and the address, and the tax number and the phone below them."""
    document = reader.document
    if all(map(_is_logo, top.logo)):
        document.variable_text("logo", *top.logo)
    is_block = is_single_block(top.seller, SELLER_LEFT, DISTANCES)
    if not is_block or not _is_centred(top.seller):
        return
    above, phone = reader.split_last(top.seller, PHONE_ENTRY)
    lines, tax_number = reader.split_above_last(above, TAX_ENTRY)
    has_other_label = reader.is_foreign and any(map(find_some_label, lines))
    if has_other_label or not read_free_text(document, "seller", lines, clear=CLEAR_LABELS, usual=USUAL):
        return
    STATUS.warn_about_lines(document, lines)
    reader.read_entry("seller_tax_number", tax_number, TAX_NUMBER, USUAL_TAX_NUMBER)
    reader.read_phone(phone)


def read_bank(reader: Reader, top: Top) -> None:
    """Reads the bank name and the account number. Without a bank name its line stays empty."""
    if not is_single_block(top.bank, BANK_LEFT, DISTANCES):
        return
    lines, account = reader.split_last(top.bank, ACCOUNT_ENTRY)
    name = reader.split_first(lines, BANK_ENTRY)
    if lines and not (name and _is_beside(lines, top.seller)):
        return
    if name and reader.claim(name.wording, BANK_NAME):
        reader.document.data.read("bank_name", *name.parts)
        STATUS.warn_about_lines(reader.document, name.parts)
    if account and reader.claim(account.wording, ACCOUNT):
        reader.document.data.read("bank_account", *account.parts)
        if not is_usual_account(account.joined):
            message = (
                f'The check digits of "{account.joined}" are wrong, so check that no digit is missing or too many.'
            )
            reader.document.warn("unusual_number", message, account.parts[0])


def repeat_top(reader: Reader, first: Top, other: Top) -> None:
    """Claims the parts that a later page repeats."""
    for before, after in zip(first, other, strict=True):
        reader.repeat(before, after)


def _find_number(title: Text, below: Lines) -> tuple[Lines, Lines]:
    if not below or not follows(title, below[0], *TITLE_TO_NUMBER):
        return (), ()
    cells = below[0].cells
    sentence = [cell for cell in cells if starts_at(cell, LEFT)]
    others = [cell for cell in cells if cell not in sentence]
    block = take_block(below, LINE)
    others.extend(block[1:])
    number = [line for line in others if ends_at(line, RIGHT)]
    return sentence, number


def _is_centred(seller: Lines) -> bool:
    """Tells whether the seller stands in the middle above the rule, where a lone line has less room to move."""
    if not seller:
        return False
    first, last = seller[0], seller[-1]
    room = LINE_ROOM if first == last else BLOCK_ROOM
    return is_near((first.top + last.bottom) / 2, SELLER_MIDDLE, room)


def _is_beside(lines: Lines, others: Lines) -> bool:
    """Tells whether two blocks start at the same height."""
    starts = [block[0].top for block in (lines, others) if block]
    return is_near(max(starts), min(starts))


def _is_logo(line: Text) -> bool:
    return len(line.text) == 1 and is_text(line, LOGO_SIZE)
