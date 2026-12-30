"""Makes documents with the layout Postal Services, so that a test can change one thing in them."""

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence

    Columns = Sequence[tuple[float, str]]
    # The side, the edge and the text.
    Header = tuple[str, float, str]
    Order = Callable[[list["Drawn"]], Iterable["Drawn"]]

# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
ROW = 14
FIRST_ITEM = 503.7
FIRST_OFFICE = 177.4
# What stands left of a place, as a part of the width of the text.
SHARES = MappingProxyType({"left": 0, "right": 1})
# The line below the header of the items. The size is that of the font, whose signs are narrower here.
RULE = "_" * 98
RULE_SIZE = 10.02


class Drawn(NamedTuple):
    """A text at a place: its page, its top, its edge and its size."""

    page: int
    top: float
    across: float
    text: str = ""
    side: str = "left"
    size: float = 10


def _place(top: float, page: int = 1, **columns: Header) -> Mapping[str, Drawn]:
    """Places the headers of a table by their names, each at an edge."""
    placed = {}
    for name, header in columns.items():
        side, across, text = header
        placed[name] = Drawn(page, top, across, text, side, 8)
    return placed


ITEM_HEADERS = MappingProxyType(
    {
        **_place(
            461.7,
            tariff_label=("left", 7.2, "Tariff no."),
            article_label=("left", 115.2, "Article no."),
            description_label=("left", 201.6, "Description"),
            rate_label=("right", 482.4, "VAT%"),
        ),
        **_place(
            475.2,
            unit_label=("left", 7.2, "Un."),
            quantity_label=("right", 86.4, "Quantity"),
            price_label=("right", 158.4, "Unit price"),
            net_label=("right", 230.4, "Net price"),
            discount_label=("right", 288, "Discount"),
            surcharge_label=("right", 345.6, "Surcharge"),
            base_label=("right", 417.6, "VAT base"),
            vat_label=("right", 482.4, "VAT content"),
            gross_label=("right", 554.4, "Gross"),
        ),
    }
)
OFFICE_HEADERS = MappingProxyType(
    {
        **_place(
            151.9,
            2,
            office_agreement_label=("left", 7.2, "Agreement"),
            office_label=("left", 79.2, "Post office"),
            start_label=("left", 165.6, "Inv. period"),
            end_label=("left", 230.4, "Inv. period"),
            office_net_label=("right", 360, "Net"),
            office_gross_label=("right", 424.8, "Gross"),
            reduced_net_label=("right", 489.6, "Less disc."),
            reduced_gross_label=("right", 554.4, "Less disc."),
        ),
        **_place(
            163.9,
            2,
            office_agreement_end=("left", 7.2, "identifier"),
            start_label_end=("left", 165.6, "start"),
            end_label_end=("left", 230.4, "end"),
            reduced_net_end=("right", 489.6, "net"),
            reduced_gross_end=("right", 554.4, "gross"),
        ),
    }
)
# Each text above the items and in the first header of the post offices, by its name.
TEXTS: Mapping[str, Drawn] = MappingProxyType(
    {
        "title": Drawn(1, 72.2, 7.2, "INVOICE", size=14),
        "number_label": Drawn(1, 99.4, 7.2, "Invoice number:"),
        "number": Drawn(1, 111.4, 7.2, "KW-7719"),
        "mark": Drawn(1, 99.4, 554.6, "Original", "right"),
        "page_number": Drawn(1, 111.4, 554.6, "Page 1/2", "right"),
        "seller_label": Drawn(1, 135.4, 7.2, "Issuer of the invoice:"),
        "seller": Drawn(1, 147.4, 7.2, "Invented Couriers Ltd."),
        "seller_town": Drawn(1, 159.4, 7.2, "MOCK HARBOUR"),
        "seller_street": Drawn(1, 171.4, 7.2, "71 Pretend Quay"),
        "seller_code": Drawn(1, 183.4, 7.2, "00071"),
        "account_label": Drawn(1, 195.4, 7.2, "Bank account number:"),
        "account": Drawn(1, 207.4, 7.2, "00000000-00000071"),
        "swift": Drawn(1, 219.4, 7.2, "SWIFT: TESTED00"),
        "iban": Drawn(1, 231.4, 7.2, "IBAN: XX16 0000 0000 0071"),
        "tax_label": Drawn(1, 243.4, 7.2, "Tax authority number:"),
        "tax_number": Drawn(1, 255.4, 7.2, "00000071-0-00"),
        "group_label": Drawn(1, 267.4, 7.2, "Group identification no.:"),
        "group_number": Drawn(1, 279.4, 7.2, "00000072-0-00"),
        "eu_label": Drawn(1, 291.4, 7.2, "EU tax identification no.:"),
        "eu_number": Drawn(1, 303.4, 7.2, "XX00000072"),
        "issue_label": Drawn(1, 327.4, 7.2, "Date of invoice:"),
        "supply_label": Drawn(1, 339.4, 7.2, "Date of supply:"),
        "due_label": Drawn(1, 351.4, 7.2, "Payment deadline:"),
        "method_label": Drawn(1, 363.4, 7.2, "Payment method:"),
        "currency_label": Drawn(1, 375.4, 7.2, "Currency:"),
        "order_label": Drawn(1, 387.4, 7.2, "Order number:"),
        "agreement_label": Drawn(1, 399.4, 7.2, "Agreement identifier:"),
        "identifier_label": Drawn(1, 411.4, 7.2, "Identifier:"),
        "contract_label": Drawn(1, 423.4, 7.2, "Customer contract no.:"),
        "issue": Drawn(1, 327.4, 208.8, "2031.06.03"),
        "supply": Drawn(1, 339.4, 208.8, "2031.06.19"),
        "due": Drawn(1, 351.4, 208.8, "2031.06.24"),
        "method": Drawn(1, 363.4, 208.8, "Transfer"),
        "currency": Drawn(1, 375.4, 208.8, "HUF"),
        "order": Drawn(1, 387.4, 208.8, "710533"),
        "agreement": Drawn(1, 399.4, 208.8, "880417"),
        "identifier": Drawn(1, 411.4, 208.8, "KWM"),
        "contract": Drawn(1, 423.4, 208.8, "990417"),
        "mailing_label": Drawn(1, 135.4, 280.8, "Mailing address:"),
        "mailing": Drawn(1, 147.4, 280.8, "Kite Works Mock Ltd."),
        "mailing_town": Drawn(1, 159.4, 280.8, "TRIAL KNOLL"),
        "mailing_street": Drawn(1, 171.4, 280.8, "Box 17"),
        "mailing_code": Drawn(1, 183.4, 280.8, "00418"),
        "site_label": Drawn(1, 207.4, 280.8, "Name and address of site:"),
        "site": Drawn(1, 219.4, 280.8, "Kite Works Mock Yard"),
        "site_town": Drawn(1, 231.4, 280.8, "TRIAL KNOLL"),
        "site_street": Drawn(1, 243.4, 280.8, "19 Sample Dune"),
        "site_code": Drawn(1, 255.4, 280.8, "00419"),
        "buyer_label": Drawn(1, 279.4, 280.8, "Buyer name, registered seat:"),
        "buyer": Drawn(1, 291.4, 280.8, "Kite Works Mock Ltd."),
        "buyer_town": Drawn(1, 303.4, 280.8, "TRIAL KNOLL"),
        "buyer_street": Drawn(1, 315.4, 280.8, "17 Sample Dune"),
        "buyer_postcode": Drawn(1, 327.4, 280.8, "00417"),
        "code_label": Drawn(1, 339.4, 280.8, "Buyer code:"),
        "code": Drawn(1, 339.4, 482.4, "417071"),
        "buyer_tax_label": Drawn(1, 351.4, 280.8, "Buyer tax authority number:"),
        "buyer_tax_number": Drawn(1, 363.4, 280.8, "00000417-0-00"),
        **ITEM_HEADERS,
        "rule": Drawn(1, 488, 7.2, RULE, size=RULE_SIZE),
        "footer": Drawn(1, 761.7, 7.2, "Kite tips: www.example.org/wind", size=8),
        "footer_end": Drawn(1, 773.7, 7.2, "Nobody has to pay this made-up invoice.", size=8),
        "second_number_label": Drawn(2, 75.4, 7.2, "Invoice number:"),
        "second_number": Drawn(2, 87.4, 7.2, "KW-7719"),
        "second_mark": Drawn(2, 75.4, 554.6, "Original", "right"),
        "second_page_number": Drawn(2, 87.4, 554.6, "Page 2/2", "right"),
        "offices_title": Drawn(2, 137.7, 7.2, "Informational data", size=8),
        **OFFICE_HEADERS,
        "second_footer": Drawn(2, 761.7, 7.2, "Kite tips: www.example.org/wind", size=8),
        "second_footer_end": Drawn(2, 773.7, 7.2, "Nobody has to pay this made-up invoice.", size=8),
    }
)
# Those that follow the last row of a table, with the distance from it instead of the top.
BELOW_ITEMS: Mapping[str, Drawn] = MappingProxyType(
    _place(
        26,
        total_rate_label=("left", 7.2, "VAT%"),
        total_net_label=("right", 216, "BASE"),
        total_discount_label=("right", 280.8, "DISCOUNT"),
        total_surcharge_label=("right", 345.6, "SURCHARGE"),
        total_base_label=("right", 417.6, "TAXABLE"),
        total_vat_label=("right", 482.4, "VAT DUE"),
        total_gross_label=("right", 554.4, "TOTAL"),
    )
)
BELOW_RATES: Mapping[str, Drawn] = MappingProxyType(
    {
        "total_label": Drawn(1, 24.7, 7.2, "INVOICE GRAND TOTAL"),
        "total": Drawn(1, 24.7, 554.6, "88.218", "right"),
    }
)
BELOW_OFFICES: Mapping[str, Drawn] = MappingProxyType(
    {
        "details_title": Drawn(
            2, 26, 7.2, "Informational data in detail (net value without the discount and the fuel surcharge)", size=8
        ),
        **_place(
            40,
            2,
            day_agreement_label=("left", 7.2, "Agreement"),
            day_office_label=("left", 64.8, "Post office"),
            own_code_label=("left", 165.6, "Buyer's own"),
            own_name_label=("left", 223.2, "Buyer's own name for it"),
            day_label=("left", 324, "Posting day"),
            day_net_label=("right", 439.2, "Day's value"),
        ),
        **_place(
            52,
            2,
            day_agreement_end=("left", 7.2, "identifier"),
            own_code_end=("left", 165.6, "identifier"),
            day_label_end=("left", 324, "date"),
        ),
    }
)
BELOW_DAYS: Mapping[str, Drawn] = MappingProxyType(
    {
        "days_label": Drawn(2, 14, 7.2, "Total", size=8),
        "days_total": Drawn(2, 14, 439.2, "73.595", "right", 8),
        "note": Drawn(2, 28, 7.2, "Please tie the kite before the wind turns.", size=8),
        "second_note": Drawn(2, 40, 7.2, "The knots of the harbour hold best in the rain.", size=8),
        "last_seller": Drawn(2, 64, 349.2, "Invented Couriers Ltd."),
    }
)


def _align(left: Iterable[float], right: Iterable[float] = ()) -> Columns:
    """Makes the columns of a row, first those with texts and then those with numbers."""
    texts = [(edge, "left") for edge in left]
    numbers = [(edge, "right") for edge in right]
    return (*texts, *numbers)


ARTICLE = _align((115.2, 201.6), (482.4,))
AMOUNTS = _align(
    (7.2,),
    (86.4, 158.4, 230.4, 288, 345.6, 417.6, 482.4, 554.4),
)
PRICE = _align((113.6,))
RATE = _align((7.2,), (216, 280.8, 345.6, 417.6, 482.4, 554.4))
OFFICE = _align(
    (7.2, 79.2, 165.6, 230.4),
    (360, 424.8, 489.6, 554.4),
)
DAY = _align((7.2, 64.8, 165.6, 223.2, 324), (439.2,))


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows. The values of a row stand between bars, and each item is three rows."""

    texts: Mapping[str, Drawn] = MappingProxyType(
        {**TEXTS, **BELOW_ITEMS, **BELOW_RATES, **BELOW_OFFICES, **BELOW_DAYS}
    )
    items: tuple[tuple[str, str, str], ...] = (
        ("71001|Crate of kites|20%", "PC|1.250|48.360|60.450|0|0|60.450|12.091|72.541", "HUF/1.000 PC"),
        ("71002|Errand boat, one trip|20%", "TRIP|3|2.317|6.951|0|0|6.951|1.390|8.341", ""),
        ("71003|Rope for the pier|20%", "PC|2|1.171|2.342|0|0|2.342|468|2.810", ""),
        ("71004|Lamp of the lighthouse|20%", "HR|4|803|3.212|0|0|3.212|642|3.854", ""),
        ("71005|Chart of the bay|5%", "PC|1|640|640|0|0|640|32|672", ""),
    )
    # The last one is the total.
    rates: tuple[str, ...] = (
        "5%|640|0|0|640|32|672",
        "20%|72.955|0|0|72.955|14.591|87.546",
        "TOTAL|73.595|0|0|73.595|14.623|88.218",
    )
    offices: tuple[str, ...] = (
        "880417|Kite Harbour|2031.05.01|2031.05.31|67.401|80.881|67.401|80.882",
        "880417|Mock Pier|2031.05.01|2031.05.31|6.194|7.336|6.194|7.336",
    )
    days: tuple[str, ...] = (
        "880417|Mock Pier|||2031.05.06|2.342",
        "||||2031.05.09|3.852",
        "880417|Kite Harbour|||2031.05.07|67.401",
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
        """Lists all texts, table by table."""
        *items, end = _place_items(self.items)
        totals = end.top + 26
        offices = FIRST_OFFICE - ROW
        details = offices + ROW * len(self.offices)
        end_of_days = details + 52 + ROW * len(self.days)
        rows = (
            *_place_rows(1, totals, RATE, self.rates),
            *_place_rows(2, offices, OFFICE, self.offices),
            *_place_rows(2, details + 52, DAY, self.days),
        )
        texts = (
            *self._place_texts(TEXTS, 0),
            *self._place_texts(BELOW_ITEMS, end.top),
            *self._place_texts(BELOW_RATES, totals + ROW * len(self.rates)),
            *self._place_texts(BELOW_OFFICES, details),
            *self._place_texts(BELOW_DAYS, end_of_days),
        )
        everything = (*texts, *items, *rows, *self.extra)
        return [drawn for drawn in everything if drawn.text]

    def _place_texts(self, names: Iterable[str], top: float) -> Iterator[Drawn]:
        """Places some texts by their distance from a height."""
        for name in names:
            drawn = self.texts[name]
            yield drawn._replace(top=top + drawn.top)


def make_invoice(invoice: MadeInvoice, order: Order = list, pages: Sequence[int] = (1, 2)) -> bytes:
    """Makes the PDF, with the texts of each page in some order."""
    drawn = list(order(invoice.list_drawn()))
    return make_pdf(*(_draw_page(drawn, page) for page in pages))


def _draw_page(drawn: Iterable[Drawn], page: int) -> bytes:
    own = [text for text in drawn if text.page == page]
    return b"".join(map(_draw, own))


def _place_items(items: Sequence[tuple[str, str, str]]) -> Iterator[Drawn]:
    """Places the items. The last one is an empty text at the top of the last line."""
    top = FIRST_ITEM - ROW
    for item in items:
        for columns, row in zip((ARTICLE, AMOUNTS, PRICE), item, strict=True):
            if row:
                yield from _place_rows(1, top, columns, (row,))
                top += ROW
    yield Drawn(1, top, 0)


def _place_rows(page: int, top: float, columns: Columns, rows: Sequence[str]) -> Iterator[Drawn]:
    """Places rows below a line."""
    for row in rows:
        top += ROW
        for column, text in zip(columns, row.split("|"), strict=True):
            across, side = column
            yield Drawn(page, top, across, text, side, 8)


def _draw(drawn: Drawn) -> bytes:
    text, size = drawn.text, drawn.size
    before = SHARES[drawn.side] * measure(text, size)
    baseline = drawn.top + ASCENT * size
    return draw_text(drawn.across - before, baseline, text, size)
