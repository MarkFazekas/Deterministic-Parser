"""Describes the labels between the title and the items with their values, and the order in which the layout has them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001 import labels

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text

    type Labels = Sequence[Label]

SELLER_LABELS: Labels = (
    *(labels.SELLER, labels.ACCOUNT, labels.SWIFT, labels.IBAN),
    *(labels.TAX_NUMBER, labels.GROUP_TAX_NUMBER, labels.EU_TAX_NUMBER),
)
# Their values stand behind them.
INLINE_LABELS: Labels = (labels.SWIFT, labels.IBAN)
DETAIL_LABELS: Labels = (
    *(labels.ISSUE_DATE, labels.SUPPLY_DATE, labels.DUE_DATE, labels.PAYMENT_METHOD, labels.CURRENCY),
    *(labels.ORDER_NUMBER, labels.AGREEMENT_NUMBER, labels.IDENTIFIER, labels.CONTRACT_NUMBER),
)
ADDRESS_LABELS: Labels = (labels.MAILING, labels.SITE, labels.BUYER)
BUYER_LABELS: Labels = (*ADDRESS_LABELS, labels.BUYER_CODE, labels.BUYER_TAX_NUMBER)


class Section(NamedTuple):
    """A label with the lines of its value, which stand below it or behind it."""

    title: Text
    lines: Sequence[Text]

    @property
    def bottom(self) -> float:
        """The top of the last line."""
        return self.lines[-1].top if self.lines else self.title.top


type Sections = Mapping[Label, Section]


class Head(NamedTuple):
    """The three blocks. One that is not as it should be is empty."""

    seller: Sections
    details: Sections
    buyer: Sections
