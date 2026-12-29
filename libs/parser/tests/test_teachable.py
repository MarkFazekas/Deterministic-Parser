"""Tests of the schema Invoice / Teachable with made-up receipts; the samples are in `cases`."""

from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import list_sum_warnings, parse_as
from deterministic_parser import SHIPPED_LIBRARY, Incomplete, UnknownLayout, parse_pdf
from made_receipts import NARROW, PAGE_BREAK, MadeReceipt, Row, make_receipt
from teachable import PLAIN, read_complete, read_fields, vary

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

PRODUCT, DISCOUNT, SUBTOTAL, TAX = PLAIN.rows
NEW_PAGE: Row = ((), PAGE_BREAK)
KILN: Row = (("Kiln (ID: 3)",), "$81")
SCHOOL = "Harbour Clay School"
OWNER = "Harbour Clay Ltd"
QUESTIONS, COPYRIGHT = PLAIN.last
NUMBER, *DATES = PLAIN.order
NOTICE = ("This invoice is subject to the reverse charge rule in the country of", "receipt.")
FIELDS: Mapping[str, str] = MappingProxyType(
    {
        "invoice_number": "70042",
        "purchase_date": "2031-04-05",
        "issue_date": "2031-04-07",
        "contact_name": "Sam Placeholder",
        "contact_email": "sam@mill.example.com",
        "buyer": "Fictional Mill Ltd\n7 Fictional Road",
        "buyer_tax_id": "QQ777000042",
        "delivery_address": "9 Fictional Road",
        "payment_method": "Visa- *0010\nSam Placeholder",
        "product": "Glazing at Home",
        "product_id": "70007",
        "price": "81",
        "discount_code": "CLAY",
        "discount": "-8.10",
        "subtotal": "72.90",
        "tax_rate": "10.0",
        "tax": "7.29",
        "total": "80.19",
        "currency": "USD",
        "currency_symbol": "$",
        "school": "Harbour Clay School",
        "provider": "Harbour Clay Ltd",
        "supplier": "Teachable\n1 Platform Street",
        "supplier_tax_id": "ZZ000000099",
    }
)
# The parts that a receipt can lack, each with its fields.
OPTIONAL: Mapping[str, Sequence[str]] = MappingProxyType(
    {
        "contact": ("contact_name", "contact_email"),
        "addresses": ("buyer", "buyer_tax_id", "delivery_address"),
        "order": ("invoice_number", "purchase_date", "issue_date"),
        "payment": ("payment_method",),
        "school": (),
    }
)
COUNTS = range(len(OPTIONAL) + 1)
CHOICES = tuple(choice for count in COUNTS for choice in combinations(OPTIONAL, count))


def make_rows(*amounts: str) -> tuple[Row, ...]:
    """Gives other amounts to the rows of the plain receipt."""
    labels = [label for label, _ in PLAIN.rows]
    return tuple(zip(labels, amounts, strict=True))


def start_page(*names: str) -> MadeReceipt:
    """Moves some texts that stand side by side to the next page."""
    changes = {name: (PAGE_BREAK, *getattr(PLAIN, name)) for name in names}
    return vary(**changes)


def test_plain_receipt() -> None:
    answer = read_complete(PLAIN)

    assert read_fields(PLAIN) == FIELDS
    assert not answer.warnings


@pytest.mark.parametrize("missing", CHOICES)
def test_what_is_missing_is_empty(missing: Sequence[str]) -> None:
    empty = {field for part in missing for field in OPTIONAL[part]}

    fields = read_fields(vary(**dict.fromkeys(missing, ())))

    assert fields == {name: FIELDS[name] for name in FIELDS if name not in empty}


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(order=("Invoice Number: 70042", *DATES)), "invoice_number", "70042"),
        (vary(order=(NUMBER, DATES[1])), "issue_date", "2031-04-07"),
        (vary(contact=PLAIN.contact[::2]), "contact_email", "sam@mill.example.com"),
        (vary(contact=PLAIN.contact[:2]), "contact_name", "Sam Placeholder"),
        (vary(addresses=("Delivery Address", "9 Fictional Road")), "delivery_address", "9 Fictional Road"),
        (vary(addresses=("Billing Info", "1 Road", "Tax ID: QQ 777 000 042")), "buyer_tax_id", "QQ 777 000 042"),
        (vary(scale=0.8), "total", "80.19"),
        # Only the heading tells that this is no ID.
        (
            vary(heading=("Thanks for purchasing Kiln (ID: 3)",), rows=(KILN, DISCOUNT, SUBTOTAL, TAX)),
            "product",
            "Kiln (ID: 3)",
        ),
        (vary(provider=("Provider", SCHOOL), last=(QUESTIONS,)), "school", SCHOOL),
        (
            vary(school=(), provider=("Provider", OWNER), last=(COPYRIGHT,)),
            "provider",
            OWNER,
        ),
    ],
)
def test_data_is_returned_as_printed(changed: MadeReceipt, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


@pytest.mark.parametrize(
    "changed",
    [
        start_page("contact", "addresses"),
        start_page("order", "payment"),
        vary(rows=(NEW_PAGE, PRODUCT, DISCOUNT, SUBTOTAL, TAX)),
        vary(rows=(PRODUCT, NEW_PAGE, DISCOUNT, SUBTOTAL, TAX)),
        vary(rows=(PRODUCT, DISCOUNT, NEW_PAGE, SUBTOTAL, TAX)),
        vary(rows=(PRODUCT, DISCOUNT, SUBTOTAL, NEW_PAGE, TAX)),
        vary(rows=(PRODUCT, DISCOUNT, SUBTOTAL, TAX, NEW_PAGE)),
        start_page("provider", "supplier"),
        start_page("last"),
    ],
)
def test_new_page_can_start_anywhere(changed: MadeReceipt) -> None:
    assert read_fields(changed) == FIELDS


@pytest.mark.parametrize(
    ("changed", "name", "line"),
    [
        (vary(addresses=("Billing Info", "1 Road", "VAT ID: QQ777000042")), "buyer", "VAT ID: QQ777000042"),
        (vary(addresses=("Billing Info", "1 Road", "Room 5: left")), "buyer", "Room 5: left"),
        (vary(addresses=("Delivery Address", "1 Road", "Phone: 555")), "delivery_address", "Phone: 555"),
        (vary(supplier=("Supplier", "Teachable", "VAT ID: ZZ000000099")), "supplier", "VAT ID: ZZ000000099"),
    ],
)
def test_unknown_label_in_an_address_causes_a_warning(changed: MadeReceipt, name: str, line: str) -> None:
    answer = read_complete(changed)

    warnings = [(warning.code, warning.text, warning.page) for warning in answer.warnings]
    fields = answer.data.model_dump()
    assert warnings == [("labelled_line_in_text", line, 1)]
    assert fields[name].endswith(f"\n{line}")
    assert fields.get(f"{name}_tax_id") is None


def test_address_goes_on_after_a_full_page() -> None:
    floors = [f"Floor {number}" for number in range(1, 60)]
    lines = ["Billing Info", *floors]
    lines.insert(50, PAGE_BREAK)

    fields = read_fields(vary(addresses=lines))

    assert fields["buyer"] == "\n".join(floors)


def test_legal_notice_makes_the_supplier_narrow() -> None:
    supplier = ("Supplier", "Teachable", "1 Platform", "Street", "Tax ID:", "ZZ000000099")

    answer = read_complete(vary(notice=NOTICE, supplier=supplier, supplier_edge=NARROW))

    texts = {text.name: text.text for text in answer.variable_texts}
    fields = answer.data.model_dump()
    assert texts["legal_notice"] == "\n".join(NOTICE)
    assert (fields["supplier"], fields["supplier_tax_id"]) == ("Teachable\n1 Platform\nStreet", "ZZ000000099")


@pytest.mark.parametrize(
    ("amounts", "total"),
    [
        (("$82", "-$8.10", "$72.90", "$7.29"), "$80.19"),
        (("$81", "-$8.10", "$72.90", "$7.29"), "$80.20"),
        (("$81", "-$8.10", "$72.90", "$7.50"), "$80.40"),
    ],
)
def test_amounts_that_do_not_add_up_cause_a_warning(amounts: tuple[str, ...], total: str) -> None:
    rows = make_rows(*amounts)

    answer = read_complete(vary(rows=rows, total=(("Total (USD)",), total)))

    assert [warning.code for warning in answer.warnings] == ["amounts_do_not_add_up"]


@pytest.mark.parametrize(
    ("symbol", "code"),
    [("NZ$", "NZD"), ("£", "GBP"), ("$", "AUD"), ("CHF ", "CHF")],
)
def test_currency_is_the_code_of_the_total(symbol: str, code: str) -> None:
    amounts = [amount.replace("$", symbol) for _, amount in PLAIN.rows]
    total: Row = ((f"Total ({code})",), f"{symbol}80.19")

    fields = read_fields(vary(rows=make_rows(*amounts), total=total))

    assert fields["currency"] == code
    assert fields["currency_symbol"] == symbol.strip()
    assert fields["discount"] == "-8.10"


def test_header_and_footer_of_a_browser_are_no_data() -> None:
    header = ((24, 20, "05/04/2031, 10:15", 8), (250, 20, "Receipt", 8))
    footer = ((24, 825, "https://school.example.com/receipt", 8), (560, 825, "1/1", 8))

    answer = read_complete(vary(extra=(*header, *footer)))

    texts = [text.name for text in answer.variable_texts]
    assert texts[:2] == ["browser_header", "browser_footer"]
    assert answer.data.model_dump(mode="json", exclude_none=True) == FIELDS


def test_long_texts_are_read_as_they_are_broken() -> None:
    name = ("Glazing at Home with a Very Patient", "Teacher")

    fields = read_fields(
        vary(
            heading=("Thanks for purchasing Glazing at Home", "with a Very Patient Teacher"),
            order=("Order Number:", "7" * 32, "7", "Issued Date: 07 Apr 2031"),
            contact=("Contact Information", "Sam Placeholder", "sam@" + "m" * 18, "mill.example.com"),
            rows=((name, "$81"), DISCOUNT, SUBTOTAL, TAX),
        )
    )

    assert fields["product"] == "\n".join(name)
    assert fields["invoice_number"] == f"{'7' * 32}\n7"
    assert fields["contact_email"] == f"sam@{'m' * 18}\nmill.example.com"


def test_another_layout_is_unknown() -> None:
    changed = vary(
        heading=(),
        contact=("Contact",),
        addresses=("Billed to",),
        supplier=("Supplier", "Another Platform"),
    )

    assert isinstance(parse_pdf(make_receipt(changed), SHIPPED_LIBRARY), UnknownLayout)


@pytest.mark.parametrize("place", range(4))
def test_an_unclear_amount_is_no_zero(place: int) -> None:
    amounts = [amount for _, amount in PLAIN.rows]
    amounts[place] += " 5"
    receipt = vary(rows=make_rows(*amounts))
    answer = parse_as(Incomplete, make_receipt(receipt), SHIPPED_LIBRARY)

    assert not list_sum_warnings(answer)
