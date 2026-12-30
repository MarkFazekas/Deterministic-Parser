"""Makes documents with the layout DHL Duty, so that a test can change one thing in them."""

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    Columns = tuple[tuple[float, str], ...]
    Order = Callable[[list["Drawn"]], Iterable["Drawn"]]

# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
ROW_HEIGHT = 11
FIRST_ITEM = 327.4
FIRST_RATE = 457.4
# What stands left of a place, as a part of the width of the text.
SHARES = MappingProxyType({"left": 0, "middle": 0.5, "right": 1})


class Drawn(NamedTuple):
    """A text at a place: its top, its edge or middle, and its size."""

    top: float
    across: float
    text: str = ""
    side: str = "left"
    size: float = 8


# Each text with its place. The numbers of a name count the lines of a block.
TEXTS: Mapping[str, Drawn] = MappingProxyType(
    {
        "seller": Drawn(42.9, 25, "Pretend Parcels Test Ltd."),
        "seller_tax_number": Drawn(54.3, 25, "00000071-0-00", size=7),
        "seller_address": Drawn(64.3, 25, "71 Invented Quay", size=7),
        "seller_town": Drawn(74.3, 25, "00071 Sample Port", size=7),
        "website": Drawn(84.3, 25, "www.example.org", size=7),
        "waybill_barcode": Drawn(73.9, 316.5, "* 0 0 7 1 5 5 3 *", "middle"),
        "title": Drawn(88.2, 312.5, "Invoice", "middle", 11),
        "buyer": Drawn(107.1, 25, "Consignee contact :", size=7.5),
        "buyer_name": Drawn(119.3, 25, "Mock Placeholder", size=7),
        "buyer_street": Drawn(129.3, 25, "17 Pretend Road", size=7),
        "buyer_gap": Drawn(139.3, 25, size=7),
        "buyer_town": Drawn(149.3, 25, "00317 Mock Hill", size=7),
        "buyer_tax_number": Drawn(159.3, 25, "Tax number: XX00000317", size=7),
        "partner_label": Drawn(106.4, 346, "Partner code"),
        "number_label": Drawn(119.4, 346, "Invoice number"),
        "waybill_label": Drawn(132.4, 346, "Waybill number"),
        "date_label": Drawn(145.4, 346, "Date"),
        "due_label": Drawn(158.4, 346, "Due date"),
        "partner_colon": Drawn(106.1, 428, ":"),
        "number_colon": Drawn(119.1, 428, ":"),
        "waybill_colon": Drawn(132.1, 428, ":"),
        "date_colon": Drawn(145.1, 428, ":"),
        "due_colon": Drawn(158.1, 428, ":"),
        "partner": Drawn(106.4, 439, "SEASHELL"),
        "number": Drawn(119.4, 439, "PPT0000719"),
        "waybill": Drawn(132.4, 439, "0071553"),
        "date": Drawn(145.4, 439, "09/02/2031"),
        "due": Drawn(158.4, 439, "23/02/2031"),
        "shipment": Drawn(193.6, 297.5, "Shipment details", "middle", 10),
        "sender_label": Drawn(207.9, 25, "Sender IATA code:"),
        "sender": Drawn(207.9, 120, "XCC"),
        "receiver_label": Drawn(219.9, 25, "Consignee IATA code:"),
        "receiver": Drawn(219.9, 120, "XDD"),
        "contents_label": Drawn(207.9, 333, "Contents:"),
        "contents": Drawn(207.9, 428),
        "declaration_label": Drawn(219.9, 333, "Identification number:"),
        "declaration": Drawn(219.9, 428, "31XX0071TEST9"),
        "supply_label": Drawn(231.9, 333, "Date of supply:"),
        "supply": Drawn(231.9, 428, "08/02/2031"),
        "consignee_label": Drawn(243.9, 25, "Consignee:"),
        "consignee_name": Drawn(243.9, 80, "Mock Placeholder"),
        "consignee_street": Drawn(255.9, 80, "17 Pretend Road"),
        "consignee_gap": Drawn(267.9, 80),
        "consignee_town": Drawn(279.9, 80, "00317 Mock Hill"),
        "billing": Drawn(295.1, 297.5, "Billing details PPT0000719", "middle", 10),
        "item_header_0": Drawn(313.9, 25, "Name of charge"),
        "item_header_1": Drawn(313.9, 219, "Unit", "right"),
        "item_header_2": Drawn(313.9, 284, "Net amount", "right"),
        "item_header_3": Drawn(313.9, 365, "Net total", "right"),
        "item_header_4": Drawn(313.9, 425, "VAT %", "right"),
        "item_header_5": Drawn(313.9, 495, "VAT", "right"),
        "item_header_6": Drawn(313.9, 565, "Gross amount", "right"),
        "total_label": Drawn(410.9, 26, "Total:"),
        "net_total": Drawn(411.9, 355, "2,430.00", "right"),
        "vat_total": Drawn(411.9, 495, "366.00", "right"),
        "gross_total": Drawn(411.9, 564, "2,796.00", "right"),
        "breakdown": Drawn(426.1, 297.5, "VAT breakdown", "middle", 10),
        "rate_header_0": Drawn(443.9, 25, "Code"),
        "rate_header_1": Drawn(443.9, 95, "Name of code"),
        "rate_header_2": Drawn(443.9, 391, "VAT%", "right"),
        "rate_header_3": Drawn(443.9, 481, "Total tax base", "right"),
        "rate_header_4": Drawn(443.9, 571, "VAT", "right"),
        "breakdown_label": Drawn(541.9, 26, "Total VAT"),
        "breakdown_vat": Drawn(541.9, 571, "366.00", "right"),
        "public": Drawn(555.2, 297.5, "Public charges notice", "middle", 11),
        "charge_header": Drawn(570.7, 25, "Public charge details", size=8.5),
        "amount_header": Drawn(569.7, 568, "Amount", "right", 8.5),
        "duty_label": Drawn(582.7, 25, "Duty charges for identification number 31XX0071TEST9", size=8.5),
        "import_label": Drawn(594.7, 25, "VAT charges for identification number 31XX0071TEST9", size=8.5),
        "waybill_charge_label": Drawn(606.7, 25, "0071553", size=8.5),
        "public_total_label": Drawn(618.7, 25, "Total public charges", size=8.5),
        "own_label": Drawn(630.7, 25, "Other charges payable by this invoice", size=8.5),
        "payable_label": Drawn(642.7, 25, "Total payable", size=8.5),
        "duty": Drawn(582.7, 568, "3,170.00", "right", 8.5),
        "import_vat": Drawn(594.7, 568, "11,055.00", "right", 8.5),
        "waybill_charge": Drawn(606.7, 568, "0.00", "right", 8.5),
        "public_total": Drawn(618.7, 568, "14,225.00", "right", 8.5),
        "own": Drawn(630.7, 568, "2,796.00", "right", 8.5),
        "payable": Drawn(642.7, 568, "17,021.00", "right", 8.5),
        "remarks_label": Drawn(667.7, 25, "Remarks", size=8.5),
        "remark": Drawn(691.2, 25, "Keep this page with the parcel.", size=8.5),
        "second_remark": Drawn(714.2, 25, "The counter opens at nine o'clock.", size=8.5),
        "payment_label": Drawn(738.3, 39, "Payment terms:", size=7),
        "payment": Drawn(749.9, 39, "Cash"),
        "amount_barcode": Drawn(760.2, 244, "* 1 7 , 0 2 1 . 0 0 *", "middle", 6),
        "number_barcode": Drawn(758.2, 406.5, "* P P T 0 0 0 0 7 1 9 *", "middle", 6),
        "note": Drawn(774.3, 20, "Printed by a made-up program."),
        "currency": Drawn(777.4, 487, "Amount payable: HUF", "right"),
        "total": Drawn(777, 570, "17,021.00", "right", 9),
        "page_number": Drawn(805.3, 547.8, "Page 1 of 1", "middle", 7),
    }
)
# The edges of the columns of the two tables.
ITEM = (
    (25, "left"),
    (220, "right"),
    (285, "right"),
    (355, "right"),
    (425, "right"),
    (495, "right"),
    (565, "right"),
)
RATE = (
    (25, "left"),
    (90, "left"),
    (391, "right"),
    (481, "right"),
    (571, "right"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows. The values of a row stand between bars."""

    texts: Mapping[str, Drawn] = TEXTS
    items: tuple[str, ...] = (
        "Duty paperwork|2|915.00|1,830.00|20.00|366.00|2,196.00",
        "Stamps|1|600.00|600.00|0.00|0.00|600.00",
    )
    rates: tuple[str, ...] = (
        "S|Usual rate|20.00|1,830.00|366.00",
        "N|No tax|0.00|600.00|0.00",
        "P|Customs|0.00|14,225.00|0.00",
    )
    extra: tuple[Drawn, ...] = ()

    def write(self, **texts: str) -> MadeInvoice:
        """Changes some texts. An empty one is not drawn."""
        changed = dict(self.texts)
        for name, text in texts.items():
            changed[name] = changed[name]._replace(text=text)
        return replace(self, texts=changed)

    def move(self, name: str, *, right: float = 0, down: float = 0) -> MadeInvoice:
        """Moves a text."""
        drawn = self.texts[name]
        across = drawn.across + right
        top = drawn.top + down
        changed = dict(self.texts)
        changed[name] = drawn._replace(across=across, top=top)
        return replace(self, texts=changed)

    def add(self, *extra: Drawn) -> MadeInvoice:
        """Draws more texts."""
        return replace(self, extra=(*self.extra, *extra))

    def list_drawn(self) -> list[Drawn]:
        """Lists all texts from top to bottom of each table."""
        items = _place_rows(FIRST_ITEM, ITEM, self.items)
        rates = _place_rows(FIRST_RATE, RATE, self.rates)
        texts = self.texts.values()
        everything = (*texts, *items, *rates, *self.extra)
        return [drawn for drawn in everything if drawn.text]


def draw_page(invoice: MadeInvoice, order: Order = list) -> bytes:
    """Draws the page, with its texts in some order."""
    drawn = order(invoice.list_drawn())
    return b"".join(map(_draw, drawn))


def make_invoice(invoice: MadeInvoice, order: Order = list) -> bytes:
    """Makes the PDF."""
    return make_pdf(draw_page(invoice, order))


def _place_rows(top: float, columns: Columns, rows: tuple[str, ...]) -> Iterable[Drawn]:
    for row in rows:
        for column, text in zip(columns, row.split("|"), strict=True):
            across, side = column
            yield Drawn(top, across, text, side)
        top += ROW_HEIGHT


def _draw(drawn: Drawn) -> bytes:
    text, size = drawn.text, drawn.size
    before = SHARES[drawn.side] * measure(text, size)
    baseline = drawn.top + ASCENT * size
    return draw_text(drawn.across - before, baseline, text, size)
