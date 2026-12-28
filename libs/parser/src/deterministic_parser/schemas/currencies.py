"""Finds the currency that a printed symbol or code stands for."""

from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Document

# spell-checker:disable -- currency codes and symbols are no words
ISO_CODES = (
    "AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN BZD CAD CDF "
    "CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GNF GTQ GYD HKD "
    "HNL HTG HUF IDR ILS INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD "
    "MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN "
    "PYG QAR RON RSD RUB RWF SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN SVC SYP SZL THB TJS TMT TND TOP TRY "
    "TTD TWD TZS UAH UGX USD UYU UZS VES VND VUV WST XAF XCD XCG XOF XPF YER ZAR ZMW ZWG"
)
CODES = frozenset(ISO_CODES.split())

# Only symbols that a single currency uses. "$", "¥", "£" and "kr" are not here, because several currencies share them.
SYMBOLS: Mapping[str, str] = MappingProxyType(
    {
        "€": "EUR",
        "US$": "USD",
        "CA$": "CAD",
        "A$": "AUD",
        "AU$": "AUD",
        "NZ$": "NZD",
        "HK$": "HKD",
        "NT$": "TWD",
        "R$": "BRL",
        "MX$": "MXN",
        "CN¥": "CNY",
        "JP¥": "JPY",
        "₹": "INR",
        "₪": "ILS",
        "₫": "VND",
        "₴": "UAH",
        "₺": "TRY",
        "Kč": "CZK",
        "zł": "PLN",
    }
)
# spell-checker:enable

# Those that are divided into 1000 parts.
THREE_DECIMALS = frozenset(("BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"))
# Those that have no smaller unit (ISO 4217).
# spell-checker:disable-next-line -- currency codes are no words
WHOLE_CODES = "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX VND VUV XAF XOF XPF"
WHOLE_CURRENCIES = frozenset(WHOLE_CODES.split())
USUAL_DECIMALS = 2


def find_currency(printed: str) -> str | None:
    """Returns the ISO 4217 code, or nothing if the printed symbol or code does not say for certain which one it is."""
    return printed if printed in CODES else SYMBOLS.get(printed)


def count_usual_decimals(currency: str | None) -> int:
    """Counts the decimals to which amounts in a currency are rounded."""
    if currency in WHOLE_CURRENCIES:
        return 0
    return USUAL_DECIMALS + 1 if currency in THREE_DECIMALS else USUAL_DECIMALS


def derive_currency(document: Document, symbol: str, page: int) -> None:
    """Stores the symbol of the total, and the currency if the symbol says for certain which one it is."""
    document.data.derive("currency_symbol", symbol)
    currency = find_currency(symbol)
    if currency:
        document.data.derive("currency", currency)
        return
    message = f'"{symbol}" does not say for certain which currency it is, so the currency is empty.'
    document.warn("ambiguous_currency", message, page)
