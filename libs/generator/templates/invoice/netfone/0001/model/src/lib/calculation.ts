import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  readonly quantity?: string | undefined;
  /** Minutes and seconds, such as `4:30`. */
  readonly duration: string;
  readonly vatRate: string;
}

/** A section as far as the calculation reads it. */
export interface PricedSection<Item extends PricedItem> {
  readonly contractNumber: string;
  readonly phoneNumber: string;
  readonly items: readonly Item[];
}

/** Three amounts that belong together. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The items with the same rate. */
interface VatGroup {
  readonly rate: Big;
  readonly amounts: Amounts;
}

/** An item with its amounts. */
export interface CalculatedItem<Item extends PricedItem> {
  readonly item: Item;
  readonly quantity: Big;
  readonly amounts: Amounts;
}

/** The sum of what is open: a contract or a phone number. */
export interface OpenSum {
  readonly number: string;
  readonly amounts: Amounts;
}

/** A section with its amounts, and the sums of what ends with it. */
export interface CalculatedSection<Section, Item extends PricedItem> {
  readonly section: Section;
  readonly items: readonly CalculatedItem<Item>[];
  /** Only in the last section of a phone number. */
  readonly phoneTotal: OpenSum | undefined;
  /** Only in the last section of a contract. */
  readonly contractTotal: OpenSum | undefined;
}

/** The calculated amounts. */
interface InvoiceAmounts<Section, Item extends PricedItem> {
  readonly sections: readonly CalculatedSection<Section, Item>[];
  /** What makes the total a rounded amount; 0 if it already is one. */
  readonly rounding: Big;
  /** From the lowest rate to the highest, not rounded. The rounding counts as an item without tax. */
  readonly vatGroups: readonly VatGroup[];
  /** With the rounding, so the gross amount is rounded, but the two others are not. */
  readonly total: Amounts;
  /** The total, or 0 when it is negative, because then there is nothing to pay. */
  readonly payable: Big;
}

const zero: Amounts = { net: new Big(0), vat: new Big(0), gross: new Big(0) };

/**
 * Calculates an invoice as the originals do: the net amount and the tax of an item are rounded, the subtotals are sums
 * of these, and a last row rounds the gross total.
 * @param sections - In the order in which they are printed.
 * @param decimals - Of the amounts of an item.
 * @param totalDecimals - Of the gross total.
 */
export function calculateAmounts<Item extends PricedItem, Section extends PricedSection<Item>>(
  sections: readonly (PricedSection<Item> & Section)[],
  decimals: number,
  totalDecimals: number,
): InvoiceAmounts<Section, Item> {
  const calculated = sections.map((section) => ({
    section,
    items: section.items.map((item) => calculateItem(item, decimals)),
  }));
  const rows = calculated.flatMap(({ items }) => items);
  const exact = sum(rows.map(({ amounts }) => amounts));
  const rounding = exact.gross.round(totalDecimals, Big.roundHalfUp).minus(exact.gross);
  const roundingRow = { rate: '0', amounts: { net: rounding, vat: new Big(0), gross: rounding } };
  const total = sum([exact, roundingRow.amounts]);
  return {
    sections: addSubtotals(calculated),
    rounding,
    vatGroups: groupVat([
      ...rows.map(({ item, amounts }) => ({ rate: item.vatRate, amounts })),
      ...(rounding.eq(0) ? [] : [roundingRow]),
    ]),
    total,
    payable: total.gross.lt(0) ? new Big(0) : total.gross,
  };
}

/** Finds the quantity of an item: as given, the minutes of its duration in hundredths, or 1. */
function findQuantity({ quantity, duration }: PricedItem): Big {
  if (quantity !== undefined) {
    return new Big(quantity);
  }
  const [minutes = '', seconds] = duration.trim().split(':', 2);
  return seconds === undefined ? new Big(1) : new Big(seconds).div(60).plus(minutes).round(2, Big.roundHalfUp);
}

function calculateItem<Item extends PricedItem>(item: Item, decimals: number): CalculatedItem<Item> {
  const quantity = findQuantity(item);
  const net = new Big(item.unitCost).times(quantity).round(decimals, Big.roundHalfUp);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const vat = net.times(item.vatRate).times('0.01').round(decimals, Big.roundHalfUp);
  return { item, quantity, amounts: { net, vat, gross: net.plus(vat) } };
}

const nothing: OpenSum = { number: '', amounts: zero };

/** Adds the sums of each phone number and each contract to the section with which it ends. */
function addSubtotals<Item extends PricedItem, Section extends PricedSection<Item>>(
  sections: readonly { readonly section: Section; readonly items: readonly CalculatedItem<Item>[] }[],
): CalculatedSection<Section, Item>[] {
  let contract = nothing;
  let phone = nothing;
  return sections.map((calculated, index) => {
    const { section, items } = calculated;
    const amounts = items.map((item) => item.amounts);
    const starts = findStarts(section);
    contract = addTo(starts.contract ? nothing : contract, section.contractNumber, amounts);
    phone = addTo(starts.phone ? nothing : phone, section.phoneNumber, amounts);
    // The end of the table ends both.
    const ends = findStarts(sections[index + 1]?.section);
    return {
      ...calculated,
      phoneTotal: ends.phone ? closeSum(phone) : undefined,
      contractTotal: ends.contract ? closeSum(contract) : undefined,
    };
  });
}

/** Whether another contract and another phone number, or none, start with a section. No section is the end of all. */
function findStarts(section: PricedSection<PricedItem> | undefined): { contract: boolean; phone: boolean } {
  const contract = section === undefined || isFilled(section.contractNumber);
  return { contract, phone: contract || isFilled(section.phoneNumber) };
}

function closeSum(open: OpenSum): OpenSum | undefined {
  return isFilled(open.number) ? open : undefined;
}

/** Adds the amounts of a section, whose number counts if it starts something. */
function addTo(open: OpenSum, number: string, amounts: readonly Amounts[]): OpenSum {
  return { number: isFilled(number) ? number : open.number, amounts: sum([open.amounts, ...amounts]) };
}

function groupVat(rows: readonly { readonly rate: string; readonly amounts: Amounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { rate, amounts } of rows) {
    const value = new Big(rate);
    const key = value.toFixed();
    groups.set(key, { rate: value, amounts: sum([groups.get(key)?.amounts ?? zero, amounts]) });
  }
  return Array.from(groups, ([, group]) => group).toSorted((left, right) => left.rate.cmp(right.rate));
}

function sum(all: readonly Amounts[]): Amounts {
  let { net, vat, gross } = zero;
  for (const amounts of all) {
    net = net.plus(amounts.net);
    vat = vat.plus(amounts.vat);
    gross = gross.plus(amounts.gross);
  }
  return { net, vat, gross };
}

function isFilled(text: string): boolean {
  return text.trim() !== '';
}
