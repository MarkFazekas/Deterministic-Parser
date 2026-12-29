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

/** The calculated amounts of a receipt. */
interface ReceiptAmounts<Item extends PricedItem> {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  readonly subtotal: Big;
  /** What was paid. */
  readonly total: Big;
}

/** Calculates a receipt. Each item is rounded to the decimals of the currency, half away from zero, and then added. */
export function calculateAmounts<Item extends PricedItem>(input: CalculationInput<Item>): ReceiptAmounts<Item> {
  const decimals = currencyDecimals[input.currency];
  const items = input.items.map((item) => ({
    ...item,
    amount: new Big(item.unitCost).times(item.quantity).round(decimals, Big.roundHalfUp),
  }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  // A form shows amounts although the discount is still too large.
  const total = subtotal.lt(input.discount) ? new Big(0) : subtotal.minus(input.discount);
  return { items, subtotal, total };
}
