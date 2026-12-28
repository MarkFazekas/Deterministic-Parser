"""Tests of the schema Invoice / Purchase Confirmed with made-up receipts; the samples are in `cases`."""

from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, Incomplete, parse_pdf
from made_purchases import PAGE_BREAK, MadePurchase, make_purchase
from purchase_confirmed import PLAIN, leave_out, list_leftovers, list_warnings, read_complete, read_fields, vary

if TYPE_CHECKING:
    from collections.abc import Mapping

SUBTOTAL, COUPON, TAX = PLAIN.rows
LABELS = PLAIN.labels
WIDE = (18, 18)
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "kind": "receipt",
        "invoice_number": "T-501",
        "issue_date": "2031-05-03",
        "currency": "USD",
        "total": "79.20",
        "amount_paid": "79.20",
        "seller": "Maple Test Lessons\nhello@maple.example",
        "seller_address": "Maple Test Ltd\n8 Invented Lane\nPlaceholder Town",
        "seller_tax_number": "QQ000077",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "transaction_number": "TX00000TEST9",
        "payment_method": "PayPal",
        "product": "Pottery lessons with\na test wheel",
        "price": "90.00",
        "subtotal": "90.00",
        "coupon_code": "TEST-FIVE",
        "coupon_rate": "20",
        "coupon_duration": "once",
        "discount": "-18.00",
        "tax_rate": "10",
        "tax": "7.20",
    }
)
# The parts of the receipt that can be missing, and the fields that are empty then.
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "seller": ("seller",),
        "address": ("seller_address", "seller_tax_number"),
        "product": ("product",),
        "buyer": ("buyer",),
        "day": ("issue_date",),
        "number": ("invoice_number",),
        "transaction": ("transaction_number",),
        "payment": ("payment_method",),
    }
)
# One part, two parts, and all of them.
PARTS = tuple(EMPTY_FIELDS)
PAIRS = tuple(combinations(PARTS, 2))
COMBINATIONS = (*combinations(PARTS, 1), *PAIRS, PARTS)


def without(*names: str) -> dict[str, object]:
    """Returns the fields of the plain receipt without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def test_plain_receipt() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(leave_out(*missing)) == without(*empty)


@pytest.mark.parametrize("scale", [0.5, 0.8, 1.1])
def test_print_at_another_scale(scale: float) -> None:
    assert read_fields(vary(scale=scale)) == FIELDS


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(distances=WIDE), "buyer", FIELDS["buyer"]),
        (vary(seller=("Maple Test Lessons",)), "seller", "Maple Test Lessons"),
        (vary(seller=("Maple", "Lessons", "hello@maple.example")), "seller", "Maple\nLessons\nhello@maple.example"),
        (vary(address=PLAIN.address[:1]), "seller_address", "Maple Test Ltd"),
        (vary(address=("Tax #: QQ7",)), "seller_tax_number", "QQ7"),
        (vary(number=("T0000000000000", "501")), "invoice_number", "T0000000000000\n501"),
        (vary(number=("T-0000000000-", "5010000")), "invoice_number", "T-0000000000-\n5010000"),
        (
            vary(payment=("Bank transfer to a", "pretend account")),
            "payment_method",
            "Bank transfer to a\npretend account",
        ),
        (vary(payment=("Cash",), payment_move=0), "payment_method", "Cash"),
        (vary(payment_column=0.8305, payment_move=0, distances=WIDE), "payment_method", "PayPal"),
        (vary(payment=("- 0042",), payment_move=24), "card_last_digits", "0042"),
        (vary(labels=(*LABELS[:4], "Payment Method")), "payment_method", "PayPal"),
        (vary(product=("Clay: all colours",)), "product", "Clay: all colours"),
        (vary(product=("Date night with clay",)), "product", "Date night with clay"),
        (vary(picture_space=15), "product", FIELDS["product"]),
        (vary(product=(f"{PAGE_BREAK}Pottery lessons with", "a test wheel")), "product", FIELDS["product"]),
        (vary(product=(f"{PAGE_BREAK}Clay",)), "product", "Clay"),
    ],
)
def test_data_is_returned_as_printed(changed: MadePurchase, name: str, expected: object) -> None:
    assert read_fields(changed)[name] == expected


@pytest.mark.parametrize(
    ("label", "fields"),
    [
        (("Coupon", "($18.00 USD off)"), {"coupon_amount": "18.00"}),
        (("Coupon: AB", "(20% off for 3 months)"), {"coupon_code": "AB", "coupon_duration": "for 3 months"}),
        (("Coupon:", "LONG-TEST-CODE-5", "(20% off once)"), {"coupon_code": "LONG-TEST-CODE-5"}),
    ],
)
def test_coupon(label: tuple[str, ...], fields: dict[str, str]) -> None:
    rows = (SUBTOTAL, (label, COUPON[1]), TAX)
    printed = read_fields(vary(rows=rows))

    assert fields.items() <= printed.items()
    assert printed["discount"] == "-18.00"


def test_coupon_that_is_worth_more_than_the_price() -> None:
    coupon = (("Coupon: FREE", "($99.00 USD off)"), ("-$90.00",))
    total = (("Total paid",), ("$0.00",))
    changed = vary(paid=("$0.00 USD",), rows=(SUBTOTAL, coupon), total=total)

    assert not list_warnings(changed)


@pytest.mark.parametrize("printed", ["CA$ CAD", "$ CAD", "\N{POUND SIGN} GBP"])
def test_currency_with_a_symbol(printed: str) -> None:
    sign, code = printed.split()
    amount = f"{sign}1,250.00"
    changed = vary(
        paid=(f"{amount} {code}",),
        price=(amount,),
        rows=((("Subtotal",), (amount,)),),
        total=(("Total paid",), (amount,)),
    )

    assert read_fields(changed)["currency"] == code


@pytest.mark.parametrize("broken", [0, 1, 2])
def test_every_row_can_start_a_page(broken: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[broken]
    first, *others = label
    rows[broken] = ((f"{PAGE_BREAK}{first}", *others), amount)

    assert read_fields(vary(rows=tuple(rows))) == FIELDS


def test_total_at_the_start_of_a_page() -> None:
    total = ((f"{PAGE_BREAK}Total paid",), ("$79.20",))

    assert read_fields(vary(total=total)) == FIELDS


@pytest.mark.parametrize("distances", [PLAIN.distances, WIDE])
def test_buyer_that_goes_on_at_the_next_page(distances: tuple[float, float]) -> None:
    # So many lines fill the page.
    line_count = 29 if distances == WIDE else 44
    lines = ("Sample line",) * line_count
    buyer = (*lines, PAGE_BREAK, "Last line")
    fields = read_fields(vary(buyer=buyer, distances=distances))

    assert fields["buyer"] == "\n".join((*lines, "Last line"))


def test_buyer_that_goes_on_below_empty_space() -> None:
    buyer = (*PLAIN.buyer, PAGE_BREAK, "Stray")

    assert "Nowhere" in list_leftovers(vary(buyer=buyer))


def test_lines_of_a_browser() -> None:
    header = ((24, 18, "5/3/31, 9:15 AM", 8), (300, 18, "Receipt", 8))
    footer = ((24, 830, "https://maple.example", 8), (560, 830, "1/1", 8))
    answer = read_complete(vary(extra=(*header, *footer)))

    assert {text.name for text in answer.variable_texts} == {"browser_header", "browser_footer"}


@pytest.mark.parametrize(
    ("name", "line"),
    [("seller", "Phone: 5"), ("address", "VAT ID: 5"), ("buyer", "VAT ID: 5")],
)
def test_unknown_label_in_a_free_text_is_a_warning(name: str, line: str) -> None:
    changed = vary(**{name: ("Maple", line)})
    warning = only(read_complete(changed).warnings)

    assert (warning.code, warning.text) == ("labelled_line_in_text", line)


@pytest.mark.parametrize(
    "changed",
    [
        vary(total=(("Total paid",), ("$80.00",))),
        vary(paid=("$80.00 USD",)),
        vary(price=("$91.00",)),
        vary(rows=(SUBTOTAL, COUPON, (("Sales tax (20%)",), TAX[1]))),
        vary(rows=(SUBTOTAL, (("Coupon: A", "(35% off once)"), COUPON[1]), TAX)),
        vary(rows=(SUBTOTAL, (("Coupon: A", "($9.00 USD off once)"), COUPON[1]), TAX)),
    ],
    ids=["total", "paid amount", "price", "tax", "rate of the coupon", "amount of the coupon"],
)
def test_amounts_that_do_not_add_up(changed: MadePurchase) -> None:
    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}


def test_brand_of_a_card_is_not_in_the_data() -> None:
    changed = vary(payment=("- 0042",), payment_move=24)

    assert list_warnings(changed) == ["card_brand_is_a_picture"]


@pytest.mark.parametrize("name", ["title", "amount_label"])
def test_other_layout(name: str) -> None:
    answer = parse_pdf(make_purchase(vary(**{name: "Your order"})), SHIPPED_LIBRARY)

    assert isinstance(answer, Incomplete)
    assert answer.schema_version.name != "purchase-confirmed"


@pytest.mark.parametrize(
    ("changed", "label"),
    [
        (vary(rows=((("Net",), ("$90.00",)),)), "subtotal"),
        (vary(total=(("Total due",), ("$79.20",))), "total"),
        (vary(late_extra=((293.25, 800, "Total paid", 18),)), "total"),
    ],
)
def test_missing_or_second_label(changed: MadePurchase, label: str) -> None:
    answer = parse_pdf(make_purchase(changed), SHIPPED_LIBRARY)

    assert isinstance(answer, Incomplete)
    assert f'"{label}"' in (answer.failure or "")
