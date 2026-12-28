import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** What the calculation needs from an input document; every number is a decimal string. */
interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly price: string;
  readonly discount: string;
  readonly taxRate?: string | undefined;
}

/** The calculated amounts of a receipt. */
interface ReceiptAmounts {
  /** The price after the discount, which is what the tax applies to. */
  readonly subtotal: Big;
  readonly tax: Big;
  readonly total: Big;
}

/** Calculates a receipt. Only the tax needs rounding, half away from zero like the original. */
export function calculateAmounts({ currency, price, discount, taxRate = '0' }: CalculationInput): ReceiptAmounts {
  const difference = new Big(price).minus(discount);
  // A form shows amounts although the discount is still too large.
  const subtotal = difference.lt(0) ? new Big(0) : difference;
  // Big.js rounds divisions, so the percentage is a multiplication.
  const tax = subtotal.times(taxRate).times('0.01').round(currencyDecimals[currency], Big.roundHalfUp);
  return { subtotal, tax, total: subtotal.plus(tax) };
}
