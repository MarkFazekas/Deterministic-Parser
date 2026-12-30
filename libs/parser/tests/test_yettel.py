"""Tests of Invoice / Yettel: the title, the labels in two languages, the terms and the pages."""

import pytest
from made_yettel_pages import MadeBill, Stray
from yettel import (
    BOTH,
    FOREIGN,
    PLAIN,
    edit,
    find_messages,
    is_silent,
    list_items,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
    with_many_items,
    with_stray,
)

# The pages in the file, of a document with three.
WRONG_PAGES = ("1", "12", "13", "1123", "1223", "1233", "132", "213")
PERIOD_LABEL = "Invoiced period/Billing period"


def test_unknown_labels() -> None:
    """The English halves, the places and the sums give the same data, but nobody knows what the first title means."""
    known, foreign = read_fields(PLAIN), read_fields(FOREIGN)
    for name in ("title", "copy_note", "notes"):
        assert known.pop(name) != foreign.pop(name)
    for name in ("kind", "direct_debit_id"):
        known.pop(name)

    assert foreign == known
    assert not list_warnings(FOREIGN)
    labels = {warning.label for warning in read_complete(FOREIGN).warnings}
    assert {"due date", "amount to pay", "closing balance", "VAT base"} <= labels


def test_one_known_label_tells_the_language() -> None:
    """In a known language, an unknown label means something else."""
    labels = dict(FOREIGN.labels)
    labels.pop("Way to pay")

    assert "Who settles/" in " ".join(list_leftovers(vary(FOREIGN, labels=labels)))


@BOTH
def test_order_of_text(bill: MadeBill) -> None:
    assert read_complete(vary(bill, is_reversed=True)) == read_complete(bill)


@pytest.mark.parametrize("title", ["Credit note / Invoice", "Settlement / Credit note", "Cancelled bill / Invoice"])
@BOTH
def test_unknown_title(bill: MadeBill, title: str) -> None:
    answer = read_complete(vary(bill, title=title))

    assert answer.data.model_dump()["kind"] is None
    assert title in find_messages(answer, "unknown_kind")


@pytest.mark.parametrize(
    ("label", "other"),
    [
        (PERIOD_LABEL, "Invoiced period/Credit period"),
        ("Date of bill/Invoice date", "Date of bill/Due date"),
        ("Bill number/Invoice number", "Bill number/Order number"),
        ("Lantern number/Lantern ID", "Lantern number/Walrus ID"),
        ("Pay no later than/Payment due date", "Paid on/Payment due date"),
    ],
)
def test_label_with_another_meaning(label: str, other: str) -> None:
    """Both halves of a label have to be known."""
    leftovers = list_leftovers(edit(PLAIN, label, other, 0))

    assert other in " ".join(leftovers)


@BOTH
def test_swapped_labels(bill: MadeBill) -> None:
    due = f"{bill.labels.get('Pay no later than', 'Pay no later than')}/Payment due date"
    issued = f"{bill.labels.get('Date of bill', 'Date of bill')}/Invoice date"
    swapped = edit(edit(bill, due, issued, 0), issued, due, 0)

    leftovers = " ".join(list_leftovers(swapped))
    assert bill.due in leftovers
    assert bill.issued in leftovers


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("number", "LS-3102-731 8"),
        ("number", "Paid"),
        ("number", "2031.03.06."),
        ("customer", "731731 Paid"),
        ("billing_id", "Closing balance"),
        ("issued", "2031.02.30."),
        ("issued", "06.03.2031."),
        ("due", "2031.03.27. 7"),
        ("period", "2031.02.01."),
        ("method", "bank transfer 7"),
        ("method", "Closing balance"),
        ("method", "2031.03.06."),
    ],
)
@BOTH
def test_value_in_another_form(bill: MadeBill, name: str, text: str) -> None:
    leftovers = list_leftovers(vary(bill, **{name: text}))

    assert text in " ".join(leftovers)


@pytest.mark.parametrize("number", ["xLS-3102-731", "LS-3102PAID-731", "LS-3102-731PAID", "LS-3102-731x"])
@BOTH
def test_text_that_touches_number(bill: MadeBill, number: str) -> None:
    assert "unusual_number" in list_warnings(vary(bill, number=number))


def test_contradictory_dates() -> None:
    late = vary(PLAIN, due="2031.03.01.")
    turned = vary(PLAIN, period="2031.02.28. - 2031.02.01.")

    assert list_warnings(late) == ["contradictory_dates"]
    assert list_warnings(turned) == ["contradictory_dates"]


def test_payment_method_with_a_state() -> None:
    assert list_warnings(vary(PLAIN, method="already settled")) == ["unknown_message"]


@BOTH
def test_missing_values(bill: MadeBill) -> None:
    empty = vary(bill, due="", customer="", method="")
    message = find_messages(read_complete(empty), "part_missing")

    assert message == "The first page has no value for: due date, payment method, customer number."


@pytest.mark.parametrize("count", range(20, 62, 3))
def test_growing_table(count: int) -> None:
    """The page break moves through the whole appendix."""
    bill = with_many_items(PLAIN, count)

    names = [item["name"] for item in list_items(bill)]
    assert names == [f"Lamp {number}" for number in range(count)]
    assert read_fields(bill)["total"] == f"{12 * count}.00"


@pytest.mark.parametrize("count", range(12, 66, 9))
def test_growing_table_with_unknown_labels(count: int) -> None:
    assert len(list_items(with_many_items(FOREIGN, count))) == count


@pytest.mark.parametrize("order", WRONG_PAGES)
@BOTH
def test_wrong_pages(bill: MadeBill, order: str) -> None:
    """A page is missing, repeated or at the place of another one."""
    pages = map(int, order)

    assert not is_silent(with_many_items(bill, 60), *pages)


@pytest.mark.parametrize("page_number", ["", "{page}/9", "{page}", "1/{count}"])
def test_wrong_page_numbers(page_number: str) -> None:
    """The first page is read, but without the others nobody knows what belongs to the tables."""
    answer = read_incomplete(vary(PLAIN, page_number=page_number))

    assert "page number" in str(answer.failure)
    assert answer.data["invoice_number"] == PLAIN.number


@pytest.mark.parametrize(
    ("text", "other"),
    [
        (PLAIN.number, "LS-3102-732"),
        (PLAIN.period, "2031.01.01. - 2031.01.31."),
        (PLAIN.issued, "2031.03.07."),
        (PLAIN.buyer[0], "Kim Placeholder"),
        (PLAIN.seller[0], "Other Signals Test Ltd."),
    ],
)
def test_page_of_another_document(text: str, other: str) -> None:
    """The last place is at the top of the last page."""
    pages = with_many_items(PLAIN, 60)
    count = 4 if text == PLAIN.buyer[0] else 3

    assert other in list_leftovers(edit(pages, text, other, count - 1))


PLACES = (
    (1, 280, 60),
    (1, 49.5, 180),
    (1, 320, 330),
    (2, 49.5, 400),
    (2, 300, 800),
)


@pytest.mark.parametrize("text", ["Closing balance", "7", "Paid"])
@pytest.mark.parametrize("place", PLACES)
def test_stray_text(place: tuple[int, float, float], text: str) -> None:
    leftovers = list_leftovers(with_stray(PLAIN, Stray(*place, text)))

    assert text in " ".join(leftovers)
