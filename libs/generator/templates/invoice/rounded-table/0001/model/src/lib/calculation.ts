import Big from 'big.js';

/** A row as far as the calculation reads it. */
interface PricedRow {
  readonly unitCost: string;
  readonly quantity: string;
  readonly tax?: string | undefined;
}

/** What the calculation needs from an input document; every number is a decimal string. */
interface CalculationInput<Item extends PricedRow> {
  readonly items: readonly Item[];
  readonly shipping?: string | undefined;
  readonly taxRate: string;
}

/** The amounts of a row. */
export interface RowAmounts {
  readonly unitCost: Big;
  readonly tax: Big;
  /** With the tax. */
  readonly total: Big;
}

/** The calculated amounts, exact and all positive, also those of a credit invoice. Only printing rounds. */
interface InvoiceAmounts<Item extends PricedRow> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: RowAmounts }[];
  /** Missing without shipping costs. */
  readonly shipping: RowAmounts | undefined;
  readonly net: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice. The tax at the end is the part of the total that the rate gives, as in the original, whose
 * credit invoices print another tax beside the items. Without such a tax it is the sum of the rows.
 */
export function calculateAmounts<Item extends PricedRow>({
  items,
  shipping,
  taxRate,
}: CalculationInput<Item>): InvoiceAmounts<Item> {
  const itemRows = items.map((item) => ({ item, amounts: calculateRow(item, taxRate) }));
  const shippingRow = shipping === undefined ? undefined : calculateRow({ unitCost: shipping, quantity: '1' }, taxRate);
  let total = shippingRow?.total ?? new Big(0);
  for (const { amounts } of itemRows) {
    total = total.plus(amounts.total);
  }
  // A quotient of Big.js has 20 decimals, more than the sum of the taxes of the rows can have.
  const tax = total.times(taxRate).div(new Big(taxRate).plus(100));
  return { items: itemRows, shipping: shippingRow, net: total.minus(tax), tax, total };
}

function calculateRow({ unitCost, quantity, tax }: PricedRow, taxRate: string): RowAmounts {
  const net = new Big(unitCost).times(quantity);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const rowTax = tax === undefined ? net.times(taxRate).times('0.01') : new Big(tax);
  return { unitCost: new Big(unitCost), tax: rowTax, total: net.plus(rowTax) };
}
