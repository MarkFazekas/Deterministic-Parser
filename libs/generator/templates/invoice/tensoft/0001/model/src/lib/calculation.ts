import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly vatRate: string;
}

/** Amounts that are rounded to the decimals of the currency. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: Amounts }[];
  /** The sums of the items with the same rate, from high to low. */
  readonly vatGroups: readonly { readonly rate: string; readonly amounts: Amounts }[];
  readonly total: Amounts;
}

/** Calculates an invoice: the net amount and the VAT of each item are rounded, and all else is a sum of these. */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: number,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals) }));
  const groups = Map.groupBy(rows, ({ item }) => new Big(item.vatRate).toFixed());
  return {
    items: rows,
    vatGroups: [...groups]
      .map(([rate, group]) => ({ rate, amounts: sum(group.map(({ amounts }) => amounts)) }))
      .toSorted((left, right) => new Big(right.rate).cmp(left.rate)),
    total: sum(rows.map(({ amounts }) => amounts)),
  };
}

function calculateItem({ unitCost, quantity, vatRate }: PricedItem, decimals: number): Amounts {
  const net = new Big(unitCost).times(quantity).round(decimals, Big.roundHalfUp);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const vat = net.times(vatRate).times('0.01').round(decimals, Big.roundHalfUp);
  return { net, vat, gross: net.plus(vat) };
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
