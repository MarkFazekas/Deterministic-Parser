import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** What the calculation needs from an input document; every number is a decimal string. */
interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly items: readonly { readonly price: string }[];
  readonly taxRate?: string | undefined;
}

/** The calculated amounts of an invoice. */
interface InvoiceAmounts {
  readonly subtotal: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice. The tax is rounded to the decimals of the currency, half away from zero. A later payment does
 * not count, because the buyer has not paid it yet.
 */
export function calculateAmounts({ currency, items, taxRate = '0' }: CalculationInput): InvoiceAmounts {
  let subtotal = new Big(0);
  for (const { price } of items) {
    subtotal = subtotal.plus(price);
  }
  // Big.js rounds divisions, so a percentage is a multiplication.
  const tax = subtotal.times(taxRate).times('0.01').round(currencyDecimals[currency], Big.roundHalfUp);
  return { subtotal, tax, total: subtotal.plus(tax) };
}
