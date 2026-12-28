import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';
import type { Rounding } from './settings';

/** An item as far as the calculation reads it. */
interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
}

/** What the calculation needs from an input document; every number is a decimal string. */
export interface CalculationInput<Item extends PricedItem = PricedItem> {
  readonly currency: CurrencyCode;
  readonly settings: { readonly rounding: Rounding };
  readonly items: readonly Item[];
  readonly taxRate: string;
  readonly installmentFee: string;
}

/** The calculated amounts. */
export interface InvoiceAmounts<Item extends PricedItem = PricedItem> {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  readonly subtotal: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice; the installment fee is added after the tax. Only `per-line` rounds here. Otherwise the amounts
 * are exact, because Big.js multiplies and adds without rounding.
 */
export function calculateAmounts<Item extends PricedItem>(input: CalculationInput<Item>): InvoiceAmounts<Item> {
  const decimals = currencyDecimals[input.currency];
  const round = (amount: Big): Big =>
    input.settings.rounding === 'per-line' ? amount.round(decimals, Big.roundHalfUp) : amount;
  const items = input.items.map((item) => ({ ...item, amount: round(new Big(item.unitCost).times(item.quantity)) }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  // Big.js rounds divisions, so a percentage is a multiplication.
  const tax = round(subtotal.times(input.taxRate).times('0.01'));
  return { items, subtotal, tax, total: subtotal.plus(tax).plus(input.installmentFee) };
}
