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
  readonly taxRate: string;
}

/** The calculated amounts of an invoice. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  /** The sum of the items, before the discount. */
  readonly sum: Big;
  /** After the discount. */
  readonly subtotal: Big;
  readonly tax: Big;
  /** What was paid. */
  readonly total: Big;
}

/**
 * Calculates an invoice. Each item and the tax are rounded to the decimals of the currency, half away from zero, and
 * then added.
 */
export function calculateAmounts<Item extends PricedItem>(input: CalculationInput<Item>): InvoiceAmounts<Item> {
  const decimals = currencyDecimals[input.currency];
  const items = input.items.map((item) => ({
    ...item,
    amount: new Big(item.unitCost).times(item.quantity).round(decimals, Big.roundHalfUp),
  }));
  let sum = new Big(0);
  for (const { amount } of items) {
    sum = sum.plus(amount);
  }
  // A form shows amounts although the discount is still too large.
  const subtotal = sum.lt(input.discount) ? new Big(0) : sum.minus(input.discount);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const tax = subtotal.times(input.taxRate).times('0.01').round(decimals, Big.roundHalfUp);
  return { items, sum, subtotal, tax, total: subtotal.plus(tax) };
}
