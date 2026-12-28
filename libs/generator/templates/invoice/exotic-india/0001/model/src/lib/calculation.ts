import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** An item as far as the calculation reads it. */
interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
}

/** What the calculation needs from an input document; every number is a decimal string. */
interface CalculationInput<Item extends PricedItem> {
  readonly currency: CurrencyCode;
  readonly items: readonly Item[];
  readonly discount: string;
}

/** The calculated amounts of an invoice. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with unit cost times quantity, not yet rounded. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  /** The sum of the items, which the original does not print. */
  readonly subtotal: Big;
  readonly total: Big;
}

/** Calculates an invoice. It adds the rounded amounts of the items, half away from zero, so that the printed ones add up. */
export function calculateAmounts<Item extends PricedItem>({
  currency,
  items,
  discount,
}: CalculationInput<Item>): InvoiceAmounts<Item> {
  const pricedItems = items.map((item) => ({ ...item, amount: new Big(item.unitCost).times(item.quantity) }));
  let subtotal = new Big(0);
  for (const { amount } of pricedItems) {
    subtotal = subtotal.plus(amount.round(currencyDecimals[currency], Big.roundHalfUp));
  }
  const difference = subtotal.minus(discount);
  // A form shows amounts although the discount is still too large.
  return { items: pricedItems, subtotal, total: difference.lt(0) ? new Big(0) : difference };
}
