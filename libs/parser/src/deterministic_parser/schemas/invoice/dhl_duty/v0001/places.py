"""Knows where each text of the layout stands. Nothing moves with the content, so a text at another place is unknown."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from deterministic_parser.schema import Text

    # The top, the edge at which it is aligned, and the size. All lengths are in points.
    type Spot = tuple[float, float, float]

# A label has the name of what belongs to it, with this behind it.
LABEL = " label"
AT_LEFT: Mapping[str, Spot] = MappingProxyType(
    {
        "seller_name": (42.9, 25, 8),
        "seller_tax_number": (54.3, 25, 7),
        "seller_street": (64.3, 25, 7),
        "seller_town": (74.3, 25, 7),
        "seller_website": (84.3, 25, 7),
        "buyer label": (107.1, 25, 7.5),
        "buyer 0": (119.3, 25, 7),
        "buyer 1": (129.3, 25, 7),
        "buyer 2": (139.3, 25, 7),
        "buyer 3": (149.3, 25, 7),
        "buyer 4": (159.3, 25, 7),
        "partner_code label": (106.4, 346, 8),
        "partner_code colon": (106.1, 428, 8),
        "invoice_number label": (119.4, 346, 8),
        "invoice_number colon": (119.1, 428, 8),
        "waybill_number label": (132.4, 346, 8),
        "waybill_number colon": (132.1, 428, 8),
        "issue_date label": (145.4, 346, 8),
        "issue_date colon": (145.1, 428, 8),
        "due_date label": (158.4, 346, 8),
        "due_date colon": (158.1, 428, 8),
        "partner_code": (106.4, 439, 8),
        "invoice_number": (119.4, 439, 8),
        "waybill_number": (132.4, 439, 8),
        "issue_date": (145.4, 439, 8),
        "due_date": (158.4, 439, 8),
        "sender_iata_code label": (207.9, 25, 8),
        "sender_iata_code": (207.9, 120, 8),
        "consignee_iata_code label": (219.9, 25, 8),
        "consignee_iata_code": (219.9, 120, 8),
        "contents label": (207.9, 333, 8),
        "identification_number label": (219.9, 333, 8),
        "identification_number": (219.9, 428, 8),
        "supply_date label": (231.9, 333, 8),
        "supply_date": (231.9, 428, 8),
        "consignee label": (243.9, 25, 8),
        "consignee 0": (243.9, 80, 8),
        "consignee 1": (255.9, 80, 8),
        "consignee 2": (267.9, 80, 8),
        "consignee 3": (279.9, 80, 8),
        "items name label": (313.9, 25, 8),
        "items name": (327.4, 25, 8),
        "totals label": (410.9, 26, 8),
        "vat_rates code label": (443.9, 25, 8),
        "vat_rates code": (457.4, 25, 8),
        "vat_rates name label": (443.9, 95, 8),
        "vat_rates name": (457.4, 90, 8),
        "breakdown_vat label": (541.9, 26, 8),
        "charge label": (570.7, 25, 8.5),
        "duty label": (582.7, 25, 8.5),
        "import_vat label": (594.7, 25, 8.5),
        # It has the waybill number in place of a label.
        "waybill_charge label": (606.7, 25, 8.5),
        "public_charges_total label": (618.7, 25, 8.5),
        "own_total label": (630.7, 25, 8.5),
        "charges_total label": (642.7, 25, 8.5),
        "remarks label": (667.7, 25, 8.5),
        "remark 0": (691.2, 25, 8.5),
        "remark 1": (714.2, 25, 8.5),
        "payment_method label": (738.3, 39, 7),
        "payment_method": (749.9, 39, 8),
        "closing_note": (774.3, 20, 8),
    }
)
AT_MIDDLE: Mapping[str, Spot] = MappingProxyType(
    {
        "waybill_barcode": (73.9, 316.5, 8),
        "title": (88.2, 312.5, 11),
        "shipment label": (193.6, 297.5, 10),
        "billing": (295.1, 297.5, 10),
        "breakdown label": (426.1, 297.5, 10),
        "public_charges label": (555.2, 297.5, 11),
        "amount_barcode": (760.2, 244, 6),
        "invoice_barcode": (758.2, 406.5, 6),
        "page_number": (805.3, 547.8, 7),
    }
)
# The headers "items net" and that of the totals below it do not end where their amounts do.
AT_RIGHT: Mapping[str, Spot] = MappingProxyType(
    {
        "items quantity label": (313.9, 219, 8),
        "items quantity": (327.4, 220, 8),
        "items unit_price label": (313.9, 284, 8),
        "items unit_price": (327.4, 285, 8),
        "items net label": (313.9, 365, 8),
        "items net": (327.4, 355, 8),
        "items vat_rate label": (313.9, 425, 8),
        "items vat_rate": (327.4, 425, 8),
        "items vat label": (313.9, 495, 8),
        "items vat": (327.4, 495, 8),
        "items gross label": (313.9, 565, 8),
        "items gross": (327.4, 565, 8),
        "net_total": (411.9, 355, 8),
        "vat_total": (411.9, 495, 8),
        "gross_total": (411.9, 564, 8),
        "vat_rates rate label": (443.9, 391, 8),
        "vat_rates rate": (457.4, 391, 8),
        "vat_rates base label": (443.9, 481, 8),
        "vat_rates base": (457.4, 481, 8),
        "vat_rates vat label": (443.9, 571, 8),
        "vat_rates vat": (457.4, 571, 8),
        "breakdown_vat": (541.9, 571, 8),
        "charge_amount label": (569.7, 568, 8.5),
        "duty": (582.7, 568, 8.5),
        "import_vat": (594.7, 568, 8.5),
        "waybill_charge": (606.7, 568, 8.5),
        "public_charges_total": (618.7, 568, 8.5),
        "own_total": (630.7, 568, 8.5),
        "charges_total": (642.7, 568, 8.5),
        "total label": (777.4, 487, 8),
        "total": (777, 570, 9),
    }
)
PLACES: Mapping[str, Mapping[str, Spot]] = MappingProxyType({"left": AT_LEFT, "middle": AT_MIDDLE, "right": AT_RIGHT})
# The originals differ by less than 0.1 from the stated places, and the samples stand up to 3.2 higher.
ABOVE = 3.6
BELOW = 0.9
SIDEWAYS = 0.8
SAME_SIZE = 0.3
# The texts of one row of a table differ by less than this.
SAME_ROW = 0.4
# From the top of a row of a table to the top of the next.
ROW_HEIGHT = 11
ROW_TOLERANCE = 1
# The most rows for which the box of a table has room.
MOST_ROWS = 7


class Heights(NamedTuple):
    """The highest and the lowest top that a text can have."""

    highest: float
    lowest: float

    def has(self, top: float) -> bool:
        """Tells whether a top is between them."""
        return self.highest <= top <= self.lowest


class Cell(NamedTuple):
    """A text that lies clearly apart from the others, with its measures."""

    text: Text
    top: float
    size: float
    # By the names of the sides.
    edges: Mapping[str, float]

    def is_aligned(self, name: str) -> bool:
        """Tells whether it has the edge and the size of the text with this name, at whatever height."""
        side = _find_side(name)
        _, across, size = PLACES[side][name]
        is_same_size = abs(self.size - size) <= SAME_SIZE
        return is_same_size and abs(self.edges[side] - across) <= SIDEWAYS


class Sheet:
    """The texts of a page, which are found by the names of their places."""

    def __init__(self, page: Text) -> None:
        """Measures each text once."""
        self._page = page
        self._cells = [_measure(cell) for cell in page.cells if cell.is_single]

    def find(self, name: str) -> Text | None:
        """Finds the text at a place, or nothing if there are two."""
        top = _find_top(name)
        return self._find(name, Heights(top - ABOVE, top + BELOW))

    def find_beside(self, first: Text, name: str) -> Text | None:
        """Finds the text of a column in the row of another one."""
        top = first.top
        return self._find(name, Heights(top - SAME_ROW, top + SAME_ROW))

    def list_rows(self, name: str) -> Iterator[Text]:
        """Lists the texts of a column, from the place of the first one until a row has none."""
        cell = self.find(name)
        for _ in range(MOST_ROWS):
            if cell is None:
                return
            yield cell
            top = cell.top + ROW_HEIGHT
            next_row = Heights(top - ROW_TOLERANCE, top + ROW_TOLERANCE)
            cell = self._find(name, next_row)

    def count_between(self, first: str, end: str) -> int:
        """Counts the texts from the height of one place to that of another, also those that are at no known place."""
        top = _find_top(first) - ABOVE
        bottom = _find_top(end) - ABOVE
        return len(self._page.within(top=top, bottom=bottom).cells)

    def _find(self, name: str, heights: Heights) -> Text | None:
        near = [cell for cell in self._cells if heights.has(cell.top)]
        found = [cell.text for cell in near if cell.is_aligned(name)]
        return found[0] if len(found) == 1 else None


def _measure(text: Text) -> Cell:
    left, right = text.left, text.right
    edges = {"left": left, "middle": (left + right) / 2, "right": right}
    return Cell(text, text.top, text.size, edges)


def _find_top(name: str) -> float:
    top, _, _ = PLACES[_find_side(name)][name]
    return top


def _find_side(name: str) -> str:
    sides = (side for side in PLACES if name in PLACES[side])
    return next(sides)
