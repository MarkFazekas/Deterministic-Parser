"""Tests of Invoice / DHL Duty: the rows of the tables and the sums."""

from dataclasses import replace
from itertools import repeat

import pytest
from dhl_duty import BOTH, FOREIGN, PLAIN, empty, is_noticed, list_leftovers, list_warnings, read_complete, read_fields
from made_dhl_duty import Drawn, MadeInvoice

MISTAKE = "amounts_do_not_add_up"
PAPERWORK, STAMPS = PLAIN.items
USUAL, NO_TAX, CUSTOMS = PLAIN.rates

# Rows that are not those of the totals.
ITEM_ROWS = ((), (PAPERWORK,), (STAMPS,), (STAMPS, *PLAIN.items))


def with_free_items(count: int) -> MadeInvoice:
    """Adds items without a tax to the first one, each for 600."""
    base = f"{count * 600:,}.00"
    gross = f"{2196 + count * 600:,}.00"
    total = f"{16421 + count * 600:,}.00"
    changed = replace(
        PLAIN,
        items=(PAPERWORK, *repeat(STAMPS, count)),
        rates=(USUAL, f"N|No tax|0.00|{base}|0.00", CUSTOMS),
    )
    return changed.write(
        net_total=f"{1830 + count * 600:,}.00",
        gross_total=gross,
        own=gross,
        payable=total,
        total=total,
        amount_barcode=f"*{total}*",
    )


@pytest.mark.parametrize("count", range(1, 7))
def test_number_of_items(count: int) -> None:
    invoice = with_free_items(count)

    assert len(read_fields(invoice)["items"]) == count + 1
    assert not list_warnings(invoice)


def test_more_items_than_the_box_has_room_for() -> None:
    assert "Stamps" in list_leftovers(with_free_items(7))


@pytest.mark.parametrize("name", ["total", "payable", "amount_barcode"])
def test_amount_payable_that_differs(name: str) -> None:
    """Each of the three places can be the wrong one."""
    other = "* 1 7 , 0 2 0 . 0 0 *" if name == "amount_barcode" else "17,020.00"

    assert list_leftovers(PLAIN.write(**{name: other}))
    assert list_leftovers(FOREIGN.write(**{name: other}))


def test_message_about_the_barcode() -> None:
    changed = PLAIN.write(amount_barcode="* 1 7 , 0 2 0 . 0 0 *")

    assert list_leftovers(changed) == ["* 1 7 , 0 2 0 . 0 0 *"]


@pytest.mark.parametrize("text", ["17,021.00", "* 1 7 0 2 1 *", "*17,021.00", "* 1 7 , 0 2 1 . 0 0 0 *"])
def test_barcode_in_another_form(text: str) -> None:
    assert text in list_leftovers(PLAIN.write(amount_barcode=text))


@pytest.mark.parametrize("name", ["breakdown_vat", "own"])
def test_total_that_is_not_repeated(name: str) -> None:
    assert list_leftovers(PLAIN.write(**{name: "365.00"})) == ["365.00"]


def test_public_charge_in_the_total_of_the_invoice() -> None:
    """The duty counts as an item, so the total of the invoice is too high and that of the public charges too low."""
    moved = replace(PLAIN, items=(*PLAIN.items, "Duty|1|3,170.00|3,170.00|0.00|0.00|3,170.00"))
    changed = moved.write(net_total="5,600.00", gross_total="5,966.00", own="5,966.00")

    messages = [warning.message for warning in read_complete(changed).warnings]
    assert "The gross total and the public charges add up to 20191.00, but the amount payable is 17021.00." in messages
    assert "The net amounts of the items with 0.00 % add up to 3770.00, but the VAT breakdown says 600.00." in messages


@pytest.mark.parametrize("name", ["duty", "import_vat", "waybill_charge"])
def test_public_charges_that_do_not_add_up(name: str) -> None:
    changes = {name: "5.00"}

    assert list_warnings(PLAIN.write(**changes)) == [MISTAKE]
    # Nothing else tells what each amount is there.
    assert list_leftovers(FOREIGN.write(**changes))


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (
            "P|Customs|0.00|14,224.00|0.00",
            "The public charges add up to 14225.00, but the last row of the VAT breakdown says 14224.00.",
        ),
        ("P|Customs|0.00|14,225.00|9.00", "The public charges have a VAT of 0.00, but their row says 9.00."),
        ("P|Customs|20.00|14,225.00|0.00", "The public charges have a VAT of 0.00, but their row says 20.00."),
    ],
)
def test_last_row_of_the_breakdown(row: str, message: str) -> None:
    answer = read_complete(replace(PLAIN, rates=(USUAL, NO_TAX, row)))

    assert [warning.message for warning in answer.warnings] == [message]


@pytest.mark.parametrize(
    "item",
    [
        "Duty paperwork|1|915.00|1,830.00|20.00|366.00|2,196.00",
        "Duty paperwork|2|916.00|1,830.00|20.00|366.00|2,196.00",
        "Duty paperwork|2|915.00|1,830.00|20.00|365.00|2,196.00",
        "Duty paperwork|2|915.00|1,830.00|5.00|366.00|2,196.00",
        "Duty paperwork|2|915.00|1,830.00|20.00|366.00|2,195.00",
    ],
)
def test_wrong_number_in_an_item(item: str) -> None:
    assert MISTAKE in list_warnings(replace(PLAIN, items=(item, STAMPS)))
    assert list_leftovers(replace(FOREIGN, items=(item, STAMPS)))


@pytest.mark.parametrize("name", ["Cancelled", "51.00", "09/03/2031"])
def test_name_of_a_row(name: str) -> None:
    item = STAMPS.replace("Stamps", name)
    rate = NO_TAX.replace("No tax", name)

    assert is_noticed(replace(PLAIN, items=(PAPERWORK, item)))
    assert is_noticed(replace(PLAIN, rates=(USUAL, rate, CUSTOMS)))


@pytest.mark.parametrize("rows", ITEM_ROWS)
def test_missing_or_doubled_item(rows: tuple[str, ...]) -> None:
    assert MISTAKE in list_warnings(replace(PLAIN, items=rows))


@pytest.mark.parametrize(
    "rows",
    [
        (),
        (CUSTOMS,),
        (USUAL, NO_TAX),
        (USUAL, CUSTOMS),
        (USUAL, CUSTOMS, NO_TAX),
    ],
)
def test_missing_or_moved_rate(rows: tuple[str, ...]) -> None:
    assert MISTAKE in list_warnings(replace(PLAIN, rates=rows))
    assert list_leftovers(replace(FOREIGN, rates=rows))


@BOTH
@pytest.mark.parametrize("place", range(7))
def test_item_without_a_value(invoice: MadeInvoice, place: int) -> None:
    items = (PAPERWORK, empty(STAMPS, place))

    assert list_leftovers(replace(invoice, items=items))


@BOTH
@pytest.mark.parametrize("place", range(5))
def test_rate_without_a_value(invoice: MadeInvoice, place: int) -> None:
    rates = (USUAL, empty(NO_TAX, place), CUSTOMS)

    assert list_leftovers(replace(invoice, rates=rates))


def test_rounded_vat_of_a_rate() -> None:
    """The VAT of the sum of two items is a cent more than the sum of their rounded VAT."""
    item = "Label|1|0.32|0.32|20.00|0.06|0.38"
    rate = "S|Usual rate|20.00|0.64|0.13"
    rounded = replace(PLAIN, items=(item, item), rates=(rate, CUSTOMS))
    invoice = rounded.write(
        net_total="0.64",
        vat_total="0.13",
        gross_total="0.77",
        breakdown_vat="0.13",
        own="0.77",
        payable="14,225.77",
        total="14,225.77",
        amount_barcode="*14,225.77*",
    )

    codes = list_warnings(invoice)
    assert "rounding_difference" in codes


@pytest.mark.parametrize("quantity", ["1,000", "1.000"])
def test_quantity_that_nothing_proves(quantity: str) -> None:
    gift = f"Gift|{quantity}|0.00|0.00|0.00|0.00|0.00"

    changed = replace(PLAIN, items=(PAPERWORK, STAMPS, gift))
    assert list_warnings(changed) == ["ambiguous_number"]


@pytest.mark.parametrize("amount", ["-600.00", "600", "600.000", "600,00", "0600.00", "600.00 HUF", "6 00.00"])
def test_amount_in_another_form(amount: str) -> None:
    assert list_leftovers(PLAIN.write(net_total=amount))


def test_name_that_wraps() -> None:
    """Nobody has seen how the layout goes on below a long name, so its second line stays a leftover."""
    second = Drawn(349.4, 25, "and a second line")

    assert list_leftovers(PLAIN.add(second)) == ["and a second line"]
