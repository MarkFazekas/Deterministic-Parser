import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';
import type { Rounding } from './settings';

/** What the calculation needs from an input document; every number is a decimal string. */
export interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly settings: { readonly rounding: Rounding };
  readonly items: readonly { readonly description: string; readonly unitCost: string; readonly quantity: string }[];
  readonly discount: string;
  readonly taxRate?: string | undefined;
}

/** The calculated amounts of an invoice. */
export interface InvoiceAmounts {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (CalculationInput['items'][number] & { readonly amount: Big })[];
  readonly subtotal: Big;
  /** What the tax applies to: the subtotal after the discount. */
  readonly taxable: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice; tax applies after the discount. Only `per-line` rounds here, each line and the tax. Otherwise
 * the amounts are exact, because Big.js multiplies and adds without rounding.
 */
export function calculateAmounts(input: CalculationInput): InvoiceAmounts {
  const decimals = currencyDecimals[input.currency];
  const round = (amount: Big): Big =>
    input.settings.rounding === 'per-line' ? amount.round(decimals, Big.roundHalfUp) : amount;
  const items = input.items.map((item) => ({ ...item, amount: round(new Big(item.unitCost).times(item.quantity)) }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  const afterDiscount = subtotal.minus(input.discount);
  // A discount of the whole printed subtotal can exceed the exact one by a fraction of a cent.
  const taxable = afterDiscount.lt(0) ? new Big(0) : afterDiscount;
  // Big.js rounds divisions, so the percentage is a multiplication.
  const tax = round(taxable.times(input.taxRate ?? 0).times('0.01'));
  return { items, subtotal, taxable, tax, total: taxable.plus(tax) };
}
