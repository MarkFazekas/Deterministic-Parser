import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly vatRate?: string | undefined;
  readonly vatCode: string;
  readonly vatCodeName: string;
}

/** Amounts that are rounded to the decimals of the currency. */
interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The VAT of all items that have the same rate, or the same reason for having none. */
export interface VatGroup {
  /** Missing for items with a code instead of a rate. */
  readonly rate: string | undefined;
  /** The code and what it means; both empty for a rate. */
  readonly code: string;
  readonly name: string;
  readonly vat: Big;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: Amounts }[];
  /** The rates from high to low, then the codes in the order of the items. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Amounts;
}

/**
 * Calculates an invoice: the net amount and the VAT of an item are both rounded from the exact net amount, and
 * everything else is a sum of rounded amounts.
 */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: number,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals) }));
  const net = sum(rows.map(({ amounts }) => amounts.net));
  const vat = sum(rows.map(({ amounts }) => amounts.vat));
  return { items: rows, vatGroups: groupVat(rows), total: { net, vat, gross: net.plus(vat) } };
}

function calculateItem({ unitCost, quantity, vatRate = '0' }: PricedItem, decimals: number): Amounts {
  const exactNet = new Big(unitCost).times(quantity);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const exactVat = exactNet.times(vatRate).times('0.01');
  const net = roundAmount(exactNet, decimals);
  const vat = roundAmount(exactVat, decimals);
  return { net, vat, gross: net.plus(vat) };
}

/** Rounds half away from zero. Adding zero turns the negative zero of a credit note into a plain one. */
function roundAmount(amount: Big, decimals: number): Big {
  return new Big(0).plus(amount.round(decimals, Big.roundHalfUp));
}

function groupVat(rows: readonly { readonly item: PricedItem; readonly amounts: Amounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { item, amounts } of rows) {
    const group = nameGroup(item);
    const key = JSON.stringify(group);
    groups.set(key, { ...group, vat: amounts.vat.plus(groups.get(key)?.vat ?? 0) });
  }
  const isRate = ({ rate }: VatGroup): boolean => rate !== undefined;
  const all = [...groups].map(([, group]) => group);
  return [
    ...all.filter((group) => isRate(group)).toSorted((left, right) => new Big(right.rate ?? 0).cmp(left.rate ?? 0)),
    ...all.filter((group) => !isRate(group)),
  ];
}

function nameGroup({ vatRate = '0', vatCode, vatCodeName }: PricedItem): Omit<VatGroup, 'vat'> {
  const code = vatCode.trim();
  return code === ''
    ? { rate: new Big(vatRate).toFixed(), code: '', name: '' }
    : { rate: undefined, code, name: vatCodeName.trim() };
}

function sum(amounts: readonly Big[]): Big {
  let total = new Big(0);
  for (const amount of amounts) {
    total = total.plus(amount);
  }
  return total;
}
