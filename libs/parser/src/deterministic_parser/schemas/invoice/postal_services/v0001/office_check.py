"""Compares the two tables of the post offices with each other and with the totals. A contradiction changes no value."""

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from itertools import zip_longest
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import PERCENT, ZERO, Mismatch, compare, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schemas.invoice.postal_services.v0001.amounts import (
        DetailNumbers,
        ItemNumbers,
        Key,
        Numbers,
        OfficeNumbers,
    )

    type Nets = Mapping[Key, Sequence[Decimal]]
    type Net = Decimal | None

# The gross amount of a post office adds up the VAT of its items before the difference of rounding is taken by one of
# them. In units of the last decimal: one causes no warning, up to five is a rounding, and more is a mistake.
USUAL_DIFFERENCE = 1
MOST_DIFFERENCE = 5
DIFFER = "offices_differ"
# In days. All originals have a period of a month.
LONGEST_PERIOD = 366


class OfficeSums(NamedTuple):
    """The numbers of both tables. The second one has a printed total."""

    offices: Sequence[OfficeNumbers]
    details: Sequence[DetailNumbers]
    details_total: Decimal
    decimals: int


def find_office_mistakes(sums: OfficeSums, numbers: Numbers | None) -> Iterator[Mismatch]:
    """Describes everything that does not agree. The totals can be missing."""
    decimals = sums.decimals
    yield from _compare_tables(sums)
    added = sum((row.net for row in sums.details), ZERO)
    yield from compare(("The days add up to", added), ("their total is", sums.details_total), decimals)
    if numbers:
        yield from _compare_totals(sums, numbers)
    for office in sums.offices:
        yield from _check_gross(office, numbers, decimals)


def find_wrong_days(sums: OfficeSums) -> Iterator[str]:
    """Describes the days that are not in the period of their post office, and periods that nobody bills."""
    periods = defaultdict(list)
    for office in sums.offices:
        periods[office.key].append(office.period)
        yield from _check_period(office)
    for row in sums.details:
        own = periods.get(row.key, [])
        for day, _ in row.days:
            fitting = [period for period in own if period.start <= day <= period.end]
            if own and not fitting:
                yield f'The day {day} is not in the period of the post office "{row.name}".'


def _check_period(office: OfficeNumbers) -> Iterator[str]:
    start, end = office.period
    if end < start:
        yield f'The period of the post office "{office.name}" ends on {end}, before it starts on {start}.'
    if (end - start).days > LONGEST_PERIOD:
        yield f'The period of the post office "{office.name}" from {start} to {end} is longer than a year.'


def find_other_agreements(sums: OfficeSums, agreement: str) -> Iterator[Mismatch]:
    """Describes the agreements in the first table that are not the one above the items. The second table repeats them."""
    printed = {office.key[0] for office in sums.offices}
    for other in sorted(printed - {agreement}) if agreement else ():
        message = f'A post office has the agreement "{other}", but the one above the items is "{agreement}".'
        yield Mismatch("contradictory_number", message)


def _compare_tables(sums: OfficeSums) -> Iterator[Mismatch]:
    """Compares the post offices in whatever order they are. Two can have the same name."""
    names = {row.key: row.name for row in sums.details}
    names.update((office.key, office.name) for office in sums.offices)
    first = _group([(office.key, office.net) for office in sums.offices])
    second = _group([(row.key, row.net) for row in sums.details])
    for key in dict.fromkeys((*first, *second)):
        nets = first.get(key, ())
        sums_of_days = second.get(key, ())
        for net, added in zip_longest(nets, sums_of_days):
            yield from _compare_office(names[key], net, added, sums.decimals)


def _group(rows: Sequence[tuple[Key, Decimal]]) -> Nets:
    groups = defaultdict(list)
    for key, net in sorted(rows):
        groups[key].append(net)
    return groups


def _compare_office(name: str, net: Net, added: Net, decimals: int) -> Iterator[Mismatch]:
    if net is None or added is None:
        # A post office without any amount has no days.
        if net or added is not None:
            place = "second" if net is None else "first"
            yield Mismatch(DIFFER, f'The post office "{name}" is only in the {place} table of the post offices.')
        return
    days = (f'The days of the post office "{name}" add up to', added)
    yield from compare(days, ("its net amount is", net), decimals)


def _compare_totals(sums: OfficeSums, numbers: Numbers) -> Iterator[Mismatch]:
    total = numbers.total
    rows = (
        ("net amounts", [office.net for office in sums.offices], total.net),
        ("net amounts less the discount", [office.reduced_net for office in sums.offices], total.vat_base),
    )
    for words, amounts, printed in rows:
        added = (f"The {words} of the post offices add up to", sum(amounts, ZERO))
        yield from compare(added, ("the total is", printed), sums.decimals)
    yield from _compare_reduced(sums, total.gross)
    # Before the difference of rounding is taken by one item.
    rounded = [_find_gross(item, sums.decimals) for item in numbers.items]
    exact = sum(rounded, ZERO)
    gross = sum((office.gross for office in sums.offices), ZERO)
    if gross != exact:
        first = ("The gross amounts of the post offices add up to", gross)
        yield describe_mismatch(first, ("the rounded ones of the items give", exact), sums.decimals, 2)


def _compare_reduced(sums: OfficeSums, total: Decimal) -> Iterator[Mismatch]:
    reduced = sum((office.reduced_gross for office in sums.offices), ZERO)
    if reduced != total:
        added = ("The gross amounts less the discount of the post offices add up to", reduced)
        printed = ("the total is", total)
        yield describe_mismatch(added, printed, sums.decimals, 2 * MOST_DIFFERENCE)


def _find_gross(item: ItemNumbers, decimals: int) -> Decimal:
    net = item.amounts.net
    return net + _round(net * item.rate * PERCENT, decimals)


def _round(exact: Decimal, decimals: int) -> Decimal:
    return exact.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def _check_gross(office: OfficeNumbers, numbers: Numbers | None, decimals: int) -> Iterator[Mismatch]:
    """Compares both gross amounts. Without a discount, both net amounts are the same."""
    if numbers and numbers.total.is_reduced:
        return
    name = office.name
    net = (f'The net amount of the post office "{name}" is', office.net)
    yield from compare(net, ("the one less the discount is", office.reduced_net), decimals)
    if not is_rounding(office.gross, office.reduced_gross, decimals, 2 * USUAL_DIFFERENCE):
        gross = (f'The gross amount of the post office "{name}" is', office.gross)
        reduced = ("the one less the discount is", office.reduced_gross)
        yield describe_mismatch(gross, reduced, decimals, 2 * MOST_DIFFERENCE)
