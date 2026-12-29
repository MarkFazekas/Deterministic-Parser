import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly discountRate: string;
  readonly vatRate?: string | undefined;
  readonly vatCode: string;
  readonly vatCodeName: string;
}

/** Amounts that are rounded to the decimals of the currency. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The items that have the same rate, or the same code instead of one. */
export interface VatGroup {
  /** Empty for items with a code. */
  readonly rate: string;
  readonly code: string;
  readonly codeName: string;
  readonly amounts: Amounts;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: Amounts }[];
  /** The rates from high to low, then the codes in the order of the items. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Amounts;
}

/** Calculates an invoice: the net amount and the VAT of each item are rounded, and all else is a sum of these. */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: number,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals) }));
  return { items: rows, vatGroups: groupVat(rows), total: sum(rows.map(({ amounts }) => amounts)) };
}

function calculateItem({ unitCost, quantity, discountRate, vatRate = '0' }: PricedItem, decimals: number): Amounts {
  // Big.js rounds divisions, so a percentage is a multiplication.
  const share = new Big(100).minus(discountRate).times('0.01');
  const exactNet = new Big(unitCost).times(quantity).times(share);
  const net = exactNet.round(decimals, Big.roundHalfUp);
  const vat = exactNet.times(vatRate).times('0.01').round(decimals, Big.roundHalfUp);
  return { net, vat, gross: net.plus(vat) };
}

function groupVat(rows: readonly { readonly item: PricedItem; readonly amounts: Amounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { item, amounts } of rows) {
    const code = item.vatCode.trim();
    const rate = code === '' ? new Big(item.vatRate ?? 0).toFixed() : '';
    const codeName = item.vatCodeName.trim();
    const key = JSON.stringify([rate, code, codeName]);
    const others = groups.get(key);
    groups.set(key, {
      rate,
      code,
      codeName,
      amounts: sum(others === undefined ? [amounts] : [others.amounts, amounts]),
    });
  }
  const all = [...groups].map(([, group]) => group);
  return [
    ...all.filter(({ rate }) => rate !== '').toSorted((left, right) => new Big(right.rate).cmp(left.rate)),
    ...all.filter(({ rate }) => rate === ''),
  ];
}

function sum(all: readonly Amounts[]): Amounts {
  let [net, vat, gross] = [new Big(0), new Big(0), new Big(0)];
  for (const amounts of all) {
    net = net.plus(amounts.net);
    vat = vat.plus(amounts.vat);
    gross = gross.plus(amounts.gross);
  }
  return { net, vat, gross };
}
