"""Tests of the currency signs that all schemas share, with made-up invoices of the layouts that print them."""

from typing import TYPE_CHECKING

import made_course_invoices
import pytest
from exotic_india import read_fields as read_order
from exotic_india import vary as vary_order
from hotmart import list_leftovers, list_warnings, read_fields, with_symbol
from pdfminer.fontmetrics import FONT_METRICS
from shift_network import list_leftovers as list_order_leftovers
from shift_network import read_fields as read_shift_order
from shift_network import vary as vary_shift_order

if TYPE_CHECKING:
    from made_orders import MadeOrder

# The font of the tests has no other signs of currencies than those of the dollar, the pound, the yen and the euro.
STAND_IN = "\N{CURRENCY SIGN}"


def draw_sign(monkeypatch: pytest.MonkeyPatch, sign: str) -> str:
    """Gives the font of the invoices a sign, and returns the letter that draws it."""
    encoding = b"<< /BaseEncoding /WinAnsiEncoding /Differences [%d /uni%04X] >>" % (ord(STAND_IN), ord(sign))
    resources = made_course_invoices.RESOURCES.replace(b"/WinAnsiEncoding", encoding)
    monkeypatch.setattr(made_course_invoices, "RESOURCES", resources)
    # The PDF does not state the width of the sign, so the amounts are placed as if it had none.
    monkeypatch.setitem(FONT_METRICS["Helvetica"][1], STAND_IN, 0)
    return STAND_IN


# spell-checker:disable -- currency codes and symbols are no words
@pytest.mark.parametrize(
    ("symbol", "amount", "currency"),
    [
        ("S$", "64.90", "SGD"),
        ("SG$", "64.90", "SGD"),
        ("EC$", "64.90", "XCD"),
        ("E\N{POUND SIGN}", "64.90", "EGP"),
        ("L\N{POUND SIGN}", "64.90", "LBP"),
        ("Ft", "64.90", "HUF"),
        ("CFPF", "1,064", "XPF"),
    ],
)
def test_sign_of_a_single_currency(symbol: str, amount: str, currency: str) -> None:
    invoice = with_symbol(symbol, amount)
    fields = read_fields(invoice)

    assert (fields["currency"], fields["currency_symbol"]) == (currency, symbol)
    assert not list_warnings(invoice)


@pytest.mark.parametrize(
    ("letters", "sign", "amount", "currency"),
    [
        ("", "\N{NAIRA SIGN}", "64.90", "NGN"),
        ("", "\N{TUGRIK SIGN}", "64.90", "MNT"),
        ("", "\N{TUGRIK SIGN}", "1,064", "MNT"),
        ("", "\N{KIP SIGN}", "1,064", "LAK"),
        ("", "\N{GUARANI SIGN}", "1,064", "PYG"),
        ("", "\N{CEDI SIGN}", "64.90", "GHS"),
        ("GH", "\N{CEDI SIGN}", "64.90", "GHS"),
        ("", "\N{TENGE SIGN}", "64.90", "KZT"),
        ("", "\N{RUBLE SIGN}", "64.90", "RUB"),
        ("", "\N{MANAT SIGN}", "64.90", "AZN"),
        ("", "\N{LARI SIGN}", "64.90", "GEL"),
        ("", "\N{WON SIGN}", "1,064", None),
        ("", "\N{PESO SIGN}", "64.90", None),
        ("", "\N{COLON SIGN}", "64.90", None),
        ("", "\N{RUPEE SIGN}", "64.90", None),
    ],
)
def test_sign_outside_the_usual_fonts(
    monkeypatch: pytest.MonkeyPatch, letters: str, sign: str, amount: str, currency: str | None
) -> None:
    drawn = letters + draw_sign(monkeypatch, sign)
    invoice = with_symbol(drawn, amount)
    fields = read_fields(invoice)

    assert fields["currency_symbol"] == letters + sign
    assert fields.get("currency") == currency
    assert ("ambiguous_currency" in list_warnings(invoice)) == (currency is None)


@pytest.mark.parametrize(
    "symbol",
    [
        *("$", "\N{POUND SIGN}", "\N{YEN SIGN}", "kr", "Rs", "C$", "T$", "s$", "XS$", "R", "FCFA"),
        # Other cases of a sign, and abbreviations of other things.
        *("ft", "FT", "Ft.", "Lt", "Rp", "RM", "KM"),
    ],
)
def test_doubtful_sign_stays_ambiguous(symbol: str) -> None:
    invoice = with_symbol(symbol, "64.90")
    fields = read_fields(invoice)

    assert "currency" not in fields
    assert fields["currency_symbol"] == symbol
    assert list_warnings(invoice) == ["ambiguous_currency"]


@pytest.mark.parametrize(
    ("symbol", "currency"),
    [("S$", "SGD"), ("Ft", "HUF")],
)
def test_sign_before_the_amounts_of_another_layout(symbol: str, currency: str) -> None:
    printed = f"{symbol}40.00"
    items = ((("ZZ1: Tile",), printed, ("Quantity: 1",)),)
    fields = read_order(vary_order(items=items, totals=(("Order Total", printed),)))

    assert (fields["currency"], fields["currency_symbol"]) == (currency, symbol)


@pytest.mark.parametrize("amount", ["12,700", "12,700.00"])
@pytest.mark.parametrize(
    ("symbol", "currency"),
    [("Ft", "HUF"), ("HUF", "HUF"), ("IDR", "IDR"), ("SEK", "SEK")],
)
def test_currency_that_is_often_printed_whole(symbol: str, currency: str, amount: str) -> None:
    fields = read_fields(with_symbol(symbol, amount))

    assert fields["currency"] == currency
    assert fields["total"] == amount.replace(",", "")


@pytest.mark.parametrize(
    "printed",
    ["Ft 12,700.0", "Ft 12.700", "IQD 12,700.00", "EUR 12,700", "S$ 12,700", "CFPF 12,700.00", "KWD 12,700"],
)
def test_other_numbers_of_decimals_are_not_clear(printed: str) -> None:
    symbol, amount = printed.split(" ")

    assert printed in list_leftovers(with_symbol(symbol, amount))


@pytest.mark.parametrize("amount", ["12700", "12.700"])
def test_dinars_of_iraq_have_three_decimals_or_none(amount: str) -> None:
    printed = amount if "." in amount else "12,700"

    assert read_fields(with_symbol("IQD", printed))["total"] == amount


def make_shift_order(price: str, other: str) -> MadeOrder:
    """Makes an order for one thing; the amounts below its total are printed in another way."""
    return vary_shift_order(
        items=(("1", ("Clay",), price, price),),
        total=("Total Purchases", price),
        payments=(("5/6/2031", ("Cash",), other),),
        total_payments=("Total Payments & Adjustments", other),
        dues=(("6/7/2031", ("Current",), other),),
        balances=(("Outstanding Balance", other), ("Balance Due Now", other)),
    )


@pytest.mark.parametrize(
    ("price", "same", "other"),
    [
        ("HUF 4,000", "HUF 0", "HUF 0.00"),
        ("HUF 4,000.00", "HUF 0.00", "HUF 0"),
        ("L\N{POUND SIGN}4,000", "L\N{POUND SIGN}0", "L\N{POUND SIGN}0.00"),
    ],
)
def test_all_amounts_have_the_decimals_of_the_total(price: str, same: str, other: str) -> None:
    fields = read_shift_order(make_shift_order(price, same))

    assert fields["currency_symbol"] == price.partition("4")[0].strip()
    assert "currency" in fields
    assert other in list_order_leftovers(make_shift_order(price, other))


# spell-checker:enable
