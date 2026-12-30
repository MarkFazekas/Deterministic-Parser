"""Checks the totals, the tax summary and the notes of Invoice / Netfone."""

import pytest
from deterministic_parser.schemas.sums import MISTAKE, ROUNDING
from made_netfone import ROWS, MadeBill
from netfone import (
    BOTH,
    PLAIN,
    change_cells,
    find_messages,
    leave_out,
    list_fields,
    list_leftovers,
    list_warnings,
    put,
    read_fields,
    read_incomplete,
    read_messages,
    vary,
)

TOTAL = 16
ROUNDING_ROW = 15
TOTALS = (("538", ROUNDING), ("541", MISTAKE))
TO_PAY = (("0", ()), ("-100", (MISTAKE,)))


def cut_off(bill: MadeBill) -> MadeBill:
    """Leaves out everything from the tax summary on, as if the rest of the last page is cut off."""
    nothing = ("", "")
    without_notes = vary(bill, footnote="", notice=(), legal=())
    without_sums = vary(without_notes, tax_summary="", rates=(), words="")
    return vary(without_sums, gross=nothing, payable=nothing)


def with_total(total: str) -> MadeBill:
    """Prints another total everywhere where it stands."""
    changed = change_cells(PLAIN, TOTAL, f"443|96|{total}")
    changed = put(changed, "gross", 1, total)
    return put(changed, "payable", 1, total)


@pytest.mark.parametrize(("total", "code"), TOTALS)
def test_total_beside_net_and_vat(total: str, code: str) -> None:
    messages = read_messages(with_total(total), code)

    assert f"The net total and the VAT total add up to 539, but the total is {total}." in messages


def test_vats_of_the_rates_one_unit_off() -> None:
    bill = put(PLAIN, "rates", 2, ("20% tax base", "442Ft", "Tax value", "89"))

    assert read_messages(bill, ROUNDING) == "The VAT amounts of the rates add up to 97, but their total is 96."
    # The one of the rate itself has to be exact.
    assert "The VAT amounts with 20 % VAT" in read_messages(bill, MISTAKE)


@pytest.mark.parametrize("field", ["net", "gross"])
def test_repeated_total_that_differs_is_left(field: str) -> None:
    changed = put(PLAIN, field, 1, "999")

    assert list_leftovers(changed) == ["999"]
    assert "999" in find_messages(read_incomplete(changed), MISTAKE)


def test_payable_that_differs() -> None:
    assert "it is 500" in read_messages(put(PLAIN, "payable", 1, "500"), MISTAKE)


@pytest.mark.parametrize(("payable", "codes"), TO_PAY)
def test_negative_total_leaves_nothing_to_pay(payable: str, codes: tuple[str, ...]) -> None:
    rows = leave_out(PLAIN, *range(12), ROUNDING_ROW)
    totals = change_cells(rows, len(rows.rows) - 1, "-100|0|-100")
    bill = vary(
        totals,
        net=(PLAIN.net[0], "-100"),
        gross=(PLAIN.gross[0], "-100"),
        rates=PLAIN.rates[:1],
        payable=(PLAIN.payable[0], payable),
    )

    assert read_fields(bill)["total"] == "-100"
    assert read_fields(bill)["amount_payable"] == payable
    assert list_warnings(bill) == list(codes)


@BOTH
def test_rounding_is_no_item(bill: MadeBill) -> None:
    fields = read_fields(bill)
    first_rate = fields["vat_rates"][0]

    assert fields["rounding"] == "-0.48"
    assert len(fields["items"]) == 4
    assert first_rate == {"rate": "0", "net": "-100", "vat": "0"}


@BOTH
@pytest.mark.parametrize("cells", ["0|1 pc|-0,6|-0,6|0|-0,6", "0|2 pc|-0,24|-0,48|0|-0,48", "20|1 pc|1|1|0,2|1,2"])
def test_other_row_is_no_rounding(bill: MadeBill, cells: str) -> None:
    answer = read_incomplete(change_cells(bill, ROUNDING_ROW, cells))

    assert "rounding" not in list_fields(answer)


@pytest.mark.parametrize("place", [0, 1, 2])
def test_missing_rate(place: int) -> None:
    rates = list(PLAIN.rates)
    rates.pop(place)

    assert list_warnings(vary(rates=tuple(rates))) == ["vat_rates_differ"]


@pytest.mark.parametrize("place", [0, 1, 2])
def test_wrong_base_of_a_rate(place: int) -> None:
    label, _, *vat = PLAIN.rates[place]
    changed = put(PLAIN, "rates", place, (label, "777Ft", *vat))

    assert "The net amounts with" in read_messages(changed, MISTAKE)


def test_currency_has_to_be_the_same() -> None:
    answer = read_incomplete(put(PLAIN, "header", 6, "Gross value (EUR)"))

    assert not {"currency", "total"} & set(list_fields(answer))


@BOTH
def test_words_of_the_total(bill: MadeBill) -> None:
    words = bill.words.replace("Ft-", "EUR-")

    assert words in list_leftovers(vary(bill, words=words))


@BOTH
def test_missing_line_leaves_the_summary(bill: MadeBill) -> None:
    answer = read_incomplete(vary(bill, words=""))

    assert "total" not in list_fields(answer)


@pytest.mark.parametrize("count", [12, ROUNDING_ROW])
def test_missing_summary_is_reported(count: int) -> None:
    rows = PLAIN.rows[:count]
    bill = cut_off(vary(rows=rows, net=("", "")))

    assert "totals." in read_messages(bill, "part_missing")


@BOTH
def test_part_of_the_summary_is_reported(bill: MadeBill) -> None:
    answer = read_incomplete(cut_off(bill))

    assert "totals." in find_messages(answer, "part_missing")
    assert "total" not in list_fields(answer)


def test_notes_on_another_page_need_a_full_one() -> None:
    broken = vary(breaks=(len(ROWS),))

    assert PLAIN.notice[0] in list_leftovers(broken)
