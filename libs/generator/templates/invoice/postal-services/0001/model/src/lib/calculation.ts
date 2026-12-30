import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitPrice: string;
  /** How many units the price is for. */
  readonly pricePer: string;
  readonly quantity: string;
  readonly vatRate: string;
}

/** Three amounts that belong together. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** An item with its amounts. */
export interface CalculatedItem<Item extends PricedItem> {
  readonly item: Item;
  readonly amounts: Amounts;
}

/** The sum of the items with the same VAT rate. */
export interface VatGroup {
  readonly rate: Big;
  readonly amounts: Amounts;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  readonly items: readonly CalculatedItem<Item>[];
  /** In the order in which the rates occur first. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Amounts;
}

/**
 * Calculates an invoice as the originals do. The VAT is calculated from the sum of each rate. If the rounded VAT of its
 * items adds up to something else, the largest item takes the difference.
 */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: number,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => {
    const net = calculateNet(item, decimals);
    const rate = new Big(item.vatRate);
    return { item, rate, amounts: withVat(net, calculateVat(net, rate, decimals)) };
  });
  const vatGroups: VatGroup[] = [];
  for (const { rate } of rows) {
    if (vatGroups.some((group) => group.rate.eq(rate))) {
      continue;
    }
    const members = rows.filter((row) => row.rate.eq(rate));
    const { net, vat: vatOfItems } = sumAmounts(members.map(({ amounts }) => amounts));
    const vat = calculateVat(net, rate, decimals);
    vatGroups.push({ rate, amounts: withVat(net, vat) });

    const [largest] = members.toSorted((left, right) => right.amounts.net.cmp(left.amounts.net));
    if (largest !== undefined) {
      largest.amounts = withVat(largest.amounts.net, largest.amounts.vat.plus(vat).minus(vatOfItems));
    }
  }
  return {
    items: rows.map(({ item, amounts }) => ({ item, amounts })),
    vatGroups,
    total: sumAmounts(vatGroups.map(({ amounts }) => amounts)),
  };
}

/** Adds up decimal strings. */
export function sumValues(values: readonly string[]): Big {
  let sum = new Big(0);
  for (const value of values) {
    sum = sum.plus(value);
  }
  return sum;
}

function calculateNet({ unitPrice, pricePer, quantity }: PricedItem, decimals: number): Big {
  return new Big(unitPrice).times(quantity).div(pricePer).round(decimals, Big.roundHalfUp);
}

function calculateVat(net: Big, rate: Big, decimals: number): Big {
  return net.times(rate).times('0.01').round(decimals, Big.roundHalfUp);
}

function withVat(net: Big, vat: Big): Amounts {
  return { net, vat, gross: net.plus(vat) };
}

function sumAmounts(all: readonly Amounts[]): Amounts {
  let net = new Big(0);
  let vat = new Big(0);
  for (const amounts of all) {
    net = net.plus(amounts.net);
    vat = vat.plus(amounts.vat);
  }
  return withVat(net, vat);
}
