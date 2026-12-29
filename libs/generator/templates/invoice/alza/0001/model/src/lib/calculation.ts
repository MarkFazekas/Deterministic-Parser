import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
interface PricedItem {
  /** Including VAT. */
  readonly unitPrice: string;
  readonly quantity: string;
  readonly vatRate: string;
}

/** The amounts of a row, rounded to the decimals of the currency. */
interface RowAmounts {
  readonly unitNet: Big;
  readonly net: Big;
  readonly vat: Big;
  readonly gross: Big;
}

/** The net amounts and the VAT of all items with the same rate. */
interface VatGroup {
  readonly rate: Big;
  readonly net: Big;
  readonly vat: Big;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: RowAmounts }[];
  /** From the highest rate to the lowest. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Big;
  /** What makes the total a multiple of the step. */
  readonly rounding: Big;
  readonly payable: Big;
}

/**
 * Calculates an invoice as the originals do. Prices include VAT, so the amount of a row is exact. Its net amount is
 * rounded, the VAT is the rest, and the net price of one unit is the rounded part of the rounded net amount.
 */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: number,
  roundingStep: string | undefined,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals) }));
  let total = new Big(0);
  for (const { amounts } of rows) {
    total = total.plus(amounts.gross);
  }
  const payable =
    roundingStep === undefined ? total : total.div(roundingStep).round(0, Big.roundHalfUp).times(roundingStep);
  return { items: rows, vatGroups: groupVat(rows), total, rounding: payable.minus(total), payable };
}

function calculateItem({ unitPrice, quantity, vatRate }: PricedItem, decimals: number): RowAmounts {
  const gross = new Big(unitPrice).times(quantity).round(decimals, Big.roundHalfUp);
  const net = gross.times(100).div(new Big(vatRate).plus(100)).round(decimals, Big.roundHalfUp);
  return { unitNet: net.div(quantity).round(decimals, Big.roundHalfUp), net, vat: gross.minus(net), gross };
}

function groupVat(rows: readonly { readonly item: PricedItem; readonly amounts: RowAmounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { item, amounts } of rows) {
    const rate = new Big(item.vatRate);
    const { net, vat } = groups.get(rate.toFixed()) ?? { net: new Big(0), vat: new Big(0) };
    groups.set(rate.toFixed(), { rate, net: net.plus(amounts.net), vat: vat.plus(amounts.vat) });
  }
  return Array.from(groups, ([, group]) => group).toSorted((left, right) => right.rate.cmp(left.rate));
}
