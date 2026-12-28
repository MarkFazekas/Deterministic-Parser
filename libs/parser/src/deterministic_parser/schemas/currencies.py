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

# Only symbols that a single currency uses, exactly as they are printed. Those that several currencies share are not
# here, such as "$", "¥", "£", "kr", "Rs", "C$", "₩", "₱" and "₡", nor those that also mean something else, such as "Rp".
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
        "S$": "SGD",
        "SG$": "SGD",
        "EC$": "XCD",
        "R$": "BRL",
        "MX$": "MXN",
        "CN¥": "CNY",
        "JP¥": "JPY",
        "₹": "INR",
        "₪": "ILS",
        "₫": "VND",
        "₴": "UAH",
        "₺": "TRY",
        "₭": "LAK",
        "₦": "NGN",
        "₮": "MNT",
        "₲": "PYG",
        "₵": "GHS",
        "GH₵": "GHS",
        "₸": "KZT",
        "₼": "AZN",
        "₽": "RUB",
        "₾": "GEL",
        "E£": "EGP",
        "L£": "LBP",
        "Kč": "CZK",
        "zł": "PLN",
        "Ft": "HUF",
        "CFPF": "XPF",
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
# Those that have a smaller unit in ISO 4217, but are often printed without it: the currency fractions of CLDR 49.1
# (`supplemental/currencyData`) give them no digits, or no digits for cash.
# spell-checker:disable -- currency codes are no words
OFTEN_WHOLE_CODES = (
    "AFN ALL AMD COP CRC CZK GYD HUF IDR IQD IRR KPW LAK LBP MGA MMK MNT MUR NOK PKR RSD SEK SOS SYP TWD TZS UZS YER"
)
# spell-checker:enable
OFTEN_WHOLE_CURRENCIES = frozenset(OFTEN_WHOLE_CODES.split())
# spell-checker:disable -- currency codes are no words
DOLLAR_CODES = "ARS AUD BBD BMD BND BSD BZD CAD CLP COP CUP DOP FJD GYD HKD JMD KYD LRD MXN NAD NZD SBD SGD SRD TTD TWD USD UYU XCD"
POUND_CODES = "EGP FKP GBP GIP LBP SDG SHP SSP SYP"
# spell-checker:enable
SHARED_SIGNS: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "$": frozenset(DOLLAR_CODES.split()),
        "£": frozenset(POUND_CODES.split()),
        "¥": frozenset(("CNY", "JPY")),
    }
)


def find_currency(printed: str) -> str | None:
    """Returns the ISO 4217 code, or nothing if the printed symbol or code does not say for certain which one it is."""
    return printed if printed in CODES else SYMBOLS.get(printed)


def can_stand_for(printed: str, code: str) -> bool:
    """Tells whether a printed symbol can mean a currency, also if it can mean others too."""
    shared = SHARED_SIGNS.get(printed, frozenset())
    return find_currency(printed) == code or code in shared


def count_usual_decimals(currency: str | None) -> int:
    """Counts the decimals to which amounts in a currency are rounded."""
    if currency in WHOLE_CURRENCIES:
        return 0
    return USUAL_DECIMALS + 1 if currency in THREE_DECIMALS else USUAL_DECIMALS


def list_possible_decimals(currency: str) -> tuple[int, ...]:
    """Lists the numbers of decimals that the total in a currency can have. The other amounts have as many as it."""
    usual = count_usual_decimals(currency)
    return (0, usual) if currency in OFTEN_WHOLE_CURRENCIES else (usual,)


def derive_currency(document: Document, symbol: str, page: int) -> None:
    """Stores the symbol of the total, and the currency if the symbol says for certain which one it is."""
    document.data.derive("currency_symbol", symbol)
    currency = find_currency(symbol)
    if currency:
        document.data.derive("currency", currency)
        return
    message = f'"{symbol}" does not say for certain which currency it is, so the currency is empty.'
    document.warn("ambiguous_currency", message, page)
