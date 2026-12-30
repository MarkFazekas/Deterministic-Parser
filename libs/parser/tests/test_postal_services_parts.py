"""Tests of the parts of Invoice / Postal Services that are not always there or not where they usually are."""

from typing import TYPE_CHECKING

import pytest
from made_postal_services import Drawn
from postal_services import BOTH, FOREIGN, PLAIN, change_row, is_noticed, list_leftovers, list_warnings, read_fields

if TYPE_CHECKING:
    from made_postal_services import MadeInvoice


@BOTH
@pytest.mark.parametrize("name", ["offices_title", "details_title", "office_label", "day_label", "start_label"])
def test_header_of_the_tables_is_not_whole(invoice: MadeInvoice, name: str) -> None:
    assert list_leftovers(invoice.write(**{name: ""}))


@BOTH
@pytest.mark.parametrize("name", ["offices_title", "details_title", "office_label", "day_label"])
def test_header_of_the_tables_at_another_place(invoice: MadeInvoice, name: str) -> None:
    assert list_leftovers(invoice.move(name, down=4))


@BOTH
@pytest.mark.parametrize("table", ["rates", "offices", "days"])
def test_amount_with_other_decimals(invoice: MadeInvoice, table: str) -> None:
    assert is_noticed(change_row(invoice, table, 1, 5, "9.777,50"))


@BOTH
def test_decimals_of_the_currency(invoice: MadeInvoice) -> None:
    """An amount in dinars has three decimals, so whole ones are of something else."""
    assert "88.218" in list_leftovers(invoice.write(currency="KWD"))


@BOTH
def test_headers_that_touch(invoice: MadeInvoice) -> None:
    """The tax base and the VAT of the rates can be so long that their headers are one text."""
    label = "TAXABLE VAT DUE" if invoice is PLAIN else "ALL LEVIED LEVY"
    changed = invoice.write(total_base_label="", total_vat_label=label)

    assert read_fields(changed)["vat_total"] == "14623"


@BOTH
def test_long_name_of_the_seller(invoice: MadeInvoice) -> None:
    """Below a name that goes on at the next line, everything stands lower."""
    first, last = "Invented Couriers of the Mock Harbour and the Pretend", "Quay Limited"
    changed = invoice.write(seller=first, last_seller="")
    changed = changed.add(Drawn(1, 159.4, 7.2, last))
    names = list(PLAIN.texts)
    for name in names[names.index("seller_town") : names.index("mailing_label")]:
        changed = changed.move(name, down=12)

    assert read_fields(changed)["seller_name"] == f"{first}\n{last}"


@BOTH
@pytest.mark.parametrize("name", ["mailing_label", "site_label", "buyer_label"])
def test_text_beside_the_label_of_an_address(invoice: MadeInvoice, name: str) -> None:
    """Only the code of the buyer has its value there."""
    stray = invoice.texts[name]._replace(across=482.4, text="7")

    assert "7" in list_leftovers(invoice.add(stray))


@BOTH
@pytest.mark.parametrize("name", ["mailing", "site", "buyer"])
def test_name_that_nearly_fills_its_line(invoice: MadeInvoice, name: str) -> None:
    """The next word had no space there, but the three lines of an address prove that the name has one line."""
    text = "Kite Works Consulting and Engineering Partners Limited"
    changed = invoice.write(**{name: text, f"{name}_street": "Unit 5, Dock Road"})

    fields = read_fields(changed)
    assert fields[f"{name}_name"] == text
    assert fields[f"{name}_address"].splitlines()[1] == "Unit 5, Dock Road"
    assert list_warnings(changed) == ["name_doubtful"]


@BOTH
@pytest.mark.parametrize("gone", ["mailing_town", "mailing_street", "mailing_code"])
def test_long_name_above_two_lines_of_an_address(invoice: MadeInvoice, gone: str) -> None:
    """A name of two lines looks like one line above a whole address."""
    names = [name for name in ("mailing_town", "mailing_street", "mailing_code") if name != gone]
    street, code = (invoice.texts[name].text for name in names)
    first = "Kite Works Consulting and Engineering Partners of Trial"
    changed = invoice.write(mailing=first, mailing_town="Limited", mailing_street=street, mailing_code=code)

    assert "name_doubtful" in list_warnings(changed)


@BOTH
def test_long_order_number(invoice: MadeInvoice) -> None:
    """A number that is too long for its column goes on at the next line."""
    rest = Drawn(1, 399.4, 208.8, "371")
    changed = invoice.write(order="71053371053").add(rest)
    for name in ("agreement", "identifier", "contract"):
        for moved in (name, f"{name}_label"):
            changed = changed.move(moved, down=12)

    assert read_fields(changed)["order_number"] == "71053371053371"


@BOTH
def test_top_of_the_second_page(invoice: MadeInvoice) -> None:
    without_number = invoice.write(second_number="")

    assert is_noticed(without_number)
    assert is_noticed(without_number.write(second_number_label=""))
    assert is_noticed(invoice.write(second_page_number=""))


def test_title_with_a_number() -> None:
    assert "BILL 17" in list_leftovers(FOREIGN.write(title="BILL 17"))
