import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** What the calculation needs from an item; every number is a decimal string. */
interface CalculationItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly discount: string;
}

/** What the calculation needs from an input document. */
interface CalculationInput<Item extends CalculationItem> {
  readonly currency: CurrencyCode;
  readonly items: readonly Item[];
  readonly taxRate: string;
}

/** A row of the table: an amount before and after tax, both rounded. */
export interface RowAmounts {
  readonly net: Big;
  readonly gross: Big;
}

/** The calculated amounts of an invoice. */
interface InvoiceAmounts<Item> {
  /** Each item as in the input, with its own row and that of its discount, which is not negative here. */
  readonly items: readonly { readonly item: Item; readonly price: RowAmounts; readonly discount: RowAmounts }[];
  readonly net: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice. Each row is rounded and the totals add the rounded rows, so that the printed amounts always
 * add up.
 */
export function calculateAmounts<Item extends CalculationItem>({
  currency,
  items,
  taxRate,
}: CalculationInput<Item>): InvoiceAmounts<Item> {
  const decimals = currencyDecimals[currency];
  const calculateRow = (amount: Big): RowAmounts => {
    const net = amount.round(decimals, Big.roundHalfUp);
    return { net, gross: addTax(net, taxRate).round(decimals, Big.roundHalfUp) };
  };
  const rows = items.map((item) => ({
    item,
    price: calculateRow(new Big(item.unitCost).times(item.quantity)),
    discount: calculateRow(new Big(item.discount)),
  }));
  let net = new Big(0);
  let total = new Big(0);
  for (const { price, discount } of rows) {
    net = net.plus(price.net).minus(discount.net);
    total = total.plus(price.gross).minus(discount.gross);
  }
  return { items: rows, net, tax: total.minus(net), total };
}

/** Adds a tax in percent, exactly. */
export function addTax(amount: Big, taxRate: string): Big {
  // Big.js rounds divisions, so the percentage is a multiplication.
  return amount.plus(amount.times(taxRate).times('0.01'));
}
