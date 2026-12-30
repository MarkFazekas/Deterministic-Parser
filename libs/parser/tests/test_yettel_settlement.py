"""Tests of Invoice / Yettel: the previous balance, the payments and an advance."""

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from made_yettel_amounts import Amounts
from yettel import BOTH, FOREIGN, PLAIN, edit, list_leftovers, list_warnings, read_fields, read_incomplete, vary

if TYPE_CHECKING:
    from made_yettel_pages import MadeBill

FIRST, SECOND = PLAIN.phones
ADVANCE = Amounts(Decimal("-1500.00"), Decimal("-300.00"), Decimal("-1800.00"))
WITH_ADVANCE = vary(PLAIN, phones=(FIRST._replace(advance=ADVANCE), SECOND))


@BOTH
def test_previous_balance_without_label(bill: MadeBill) -> None:
    """Its place, its date and the sum tell what it is."""
    fields = read_fields(vary(bill, previous=("", "2031.02.05.", "3270,00")))

    assert (fields["previous_balance"], fields["previous_balance_date"]) == ("3270.00", "2031-02-05")
    assert "previous_invoice_number" not in fields


@pytest.mark.parametrize(
    "previous",
    [("LS-3101-690", "", "3270,00"), ("LS 3101", "2031.02.05.", "3270,00"), ("Paid", "2031.02.05.", "3270,00")],
)
@BOTH
def test_unclear_previous_balance(bill: MadeBill, previous: tuple[str, ...]) -> None:
    assert read_incomplete(vary(bill, previous=previous)).failure


@BOTH
def test_first_bill(bill: MadeBill) -> None:
    fields = read_fields(vary(bill, previous=(), payments=(), until=""))

    assert "previous_balance" not in fields
    assert (fields["payments"], fields["remaining_balance"]) == ([], "0.00")


def test_several_payments() -> None:
    payments = (("Payment", "2031.02.19.", "-3000,00"), ("Cash", "2031.02.20.", "-270,00"))
    fields = read_fields(vary(PLAIN, payments=payments))

    assert [payment["payment_date"] for payment in fields["payments"]] == ["2031-02-19", "2031-02-20"]
    assert fields["remaining_balance"] == "0.00"


@pytest.mark.parametrize("day", ["2031.03.05.", "2031.03.05"])
def test_day_until_which_payments_count(day: str) -> None:
    """The originals leave out the last point."""
    assert read_fields(vary(PLAIN, until=day))["payments_until"] == "2031-03-05"


@BOTH
def test_payment_after_the_invoice(bill: MadeBill) -> None:
    assert list_warnings(edit(bill, "2031.02.19.", "2031.12.19.")) == ["contradictory_dates"]


def test_previous_balance_after_the_invoice() -> None:
    """Real documents have that."""
    assert not list_warnings(edit(PLAIN, "2031.02.05.", "2031.03.14."))


def test_missing_day_until_which_payments_count() -> None:
    assert list_warnings(vary(PLAIN, until="")) == ["part_missing"]


def test_used_advance() -> None:
    """It makes the amount to pay smaller on the first page, and in two tables of the phone number."""
    fields = read_fields(WITH_ADVANCE)
    first = fields["phone_numbers"][0]

    assert fields["total"] == "2169.00"
    assert fields["changes"] == first["changes"]
    assert fields["changes"][0]["gross"] == first["payment_changes"] == "-1800.00"
    assert (first["telecom_gross"], first["fees_gross"]) == ("3384.94", "1584.94")
    assert first["advance_left"][0]["description"] == "Advance left (20% VAT)"


def test_used_advance_fits_the_sums() -> None:
    assert not list_warnings(WITH_ADVANCE)


def test_used_advance_with_unknown_labels() -> None:
    """Nothing but its label tells what the row below the total means."""
    bill = vary(FOREIGN, phones=WITH_ADVANCE.phones)
    changed = edit(bill, "Advance left (20% VAT)", "Kept for later (20% VAT)")

    assert "Kept for later (20% VAT)" in list_leftovers(changed)


@pytest.mark.parametrize("text", ["1 500,00", "Paid", ""])
def test_change_that_is_no_advance(text: str) -> None:
    """What makes the amount larger is another thing, which the schema does not know."""
    assert read_incomplete(edit(WITH_ADVANCE, "-1 500,00", text)).failure
