"""Reads made-up documents for the tests of Invoice / Postal Services."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, parse_pdf
from made_postal_services import MadeInvoice, make_invoice

if TYPE_CHECKING:
    from deterministic_parser import ParseResult

PLAIN = MadeInvoice()
TOTAL_ROW = "ALL OF IT"
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN_RATES = tuple(row.replace("TOTAL", TOTAL_ROW) for row in PLAIN.rates)
FOREIGN = replace(PLAIN, rates=FOREIGN_RATES).write(
    title="BILL",
    number_label="Bill mark:",
    second_number_label="Bill mark:",
    mark="First",
    second_mark="First",
    page_number="Sheet 1/2",
    second_page_number="Sheet 2/2",
    seller_label="Who wrote it:",
    account_label="Money goes to:",
    tax_label="Fiscal mark:",
    group_label="Fiscal mark of all:",
    eu_label="Fiscal mark abroad:",
    issue_label="Written:",
    supply_label="Handed over:",
    due_label="Settle until:",
    method_label="Settled by:",
    currency_label="Money:",
    order_label="Wish:",
    agreement_label="Pact:",
    identifier_label="Short mark:",
    contract_label="Paper of the client:",
    mailing_label="Letters go to:",
    site_label="Yard:",
    buyer_label="Client:",
    code_label="Client mark:",
    buyer_tax_label="Fiscal mark of the client:",
    tariff_label="Customs",
    article_label="Thing",
    description_label="What it is",
    rate_label="Levy%",
    unit_label="Per",
    quantity_label="Count",
    price_label="One costs",
    net_label="Bare",
    discount_label="Less",
    surcharge_label="More",
    base_label="Levied",
    vat_label="Levy",
    gross_label="Whole",
    total_rate_label="Levy%",
    total_net_label="ALL BARE",
    total_discount_label="ALL LESS",
    total_surcharge_label="ALL MORE",
    total_base_label="ALL LEVIED",
    total_vat_label="ALL LEVY",
    total_gross_label=TOTAL_ROW,
    total_label="EVERYTHING TOGETHER",
    offices_title="Good to know",
    office_agreement_label="Pact",
    office_agreement_end="mark",
    office_label="Counter",
    start_label="From the",
    start_label_end="day",
    end_label="Until the",
    end_label_end="day",
    office_net_label="Counter bare",
    office_gross_label="Whole",
    reduced_net_label="Lowered",
    reduced_net_end="bare",
    reduced_gross_label="Lowered",
    reduced_gross_end="whole",
    details_title="Good to know, day by day",
    day_agreement_label="Pact",
    day_agreement_end="mark",
    day_office_label="Counter",
    own_code_label="Mark of",
    own_code_end="yours",
    own_name_label="Name of yours",
    day_label="Day of",
    day_label_end="the trip",
    day_net_label="On that day",
    days_label=TOTAL_ROW,
)
BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
USUAL = frozenset(("unknown_label", "unknown_kind"))


def reshape(invoice: MadeInvoice, name: str, form: str) -> MadeInvoice:
    """Puts something before or behind a text, such as "{} Paid"."""
    text = form.format(invoice.texts[name].text)
    return invoice.write(**{name: text})


def exchange(invoice: MadeInvoice, first: str, second: str) -> MadeInvoice:
    """Exchanges two texts."""
    texts = invoice.texts
    changes = {first: texts[second].text, second: texts[first].text}
    return invoice.write(**changes)


def change_cell(row: str, place: int, text: str = "") -> str:
    """Changes a value of a row, or leaves it out."""
    parts = row.split("|")
    parts[place] = text
    return "|".join(parts)


def find_top(invoice: MadeInvoice, name: str) -> float:
    """Finds the height of a text that stands below a table."""
    printed = invoice.texts[name].text
    tops = [text.top for text in invoice.list_drawn() if text.text == printed]
    return tops[0]


def change_item(invoice: MadeInvoice, place: int, line: int, column: int, text: str) -> MadeInvoice:
    """Changes one text of an item."""
    rows = list(invoice.items[place])
    rows[line] = change_cell(rows[line], column, text)
    return replace_item(invoice, place, *rows)


def replace_item(invoice: MadeInvoice, place: int, *rows: str) -> MadeInvoice:
    article, amounts, price = rows
    items = list(invoice.items)
    items[place] = (article, amounts, price)
    return replace(invoice, items=tuple(items))


def change_row(invoice: MadeInvoice, table: str, place: int, column: int, text: str) -> MadeInvoice:
    """Changes one text of the rates, the post offices or their days."""
    rows: list[str] = list(getattr(invoice, table))
    rows[place] = change_cell(rows[place], column, text)
    return replace_rows(invoice, table, rows)


def replace_rows(invoice: MadeInvoice, table: str, rows: list[str]) -> MadeInvoice:
    """Replaces all rows of a table."""
    changes: dict[str, Any] = {table: tuple(rows)}
    return replace(invoice, **changes)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    """Lists the codes of a complete parse, but not those that each document with unknown labels has."""
    is_foreign = invoice.texts["title"] == FOREIGN.texts["title"]
    codes = [warning.code for warning in read_complete(invoice).warnings]
    return [code for code in codes if not is_foreign or code not in USUAL]


def list_messages(invoice: MadeInvoice, code: str) -> list[str]:
    """Lists the messages of the warnings with a code."""
    return [warning.message for warning in read_complete(invoice).warnings if warning.code == code]


def describe_missing(invoice: MadeInvoice) -> str:
    """Returns the only message about missing parts."""
    messages = list_messages(invoice, "part_missing")
    assert len(messages) == 1
    return messages[0]


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    answer = parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_noticed(invoice: MadeInvoice) -> bool:
    """Tells whether a document is incomplete or has a warning that others do not have."""
    answer: ParseResult = parse_pdf(make_invoice(invoice), SHIPPED_LIBRARY)
    codes = {warning.code for warning in answer.warnings}
    return isinstance(answer, Incomplete) or bool(codes - USUAL)
