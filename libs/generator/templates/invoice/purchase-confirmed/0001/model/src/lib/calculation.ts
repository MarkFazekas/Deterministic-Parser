import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** What the calculation needs from an input document; every number is a decimal string. */
interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly price: string;
  readonly discount: string;
  readonly discountRate: string;
  readonly taxRate?: string | undefined;
}

/** The calculated amounts of a receipt. */
interface ReceiptAmounts {
  readonly discount: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates a receipt; the tax applies after the discount. The discount in percent and the tax are rounded to the
 * decimals of the currency, half away from zero.
 */
export function calculateAmounts(input: CalculationInput): ReceiptAmounts {
  // Big.js rounds divisions, so a percentage is a multiplication.
  const share = (amount: Big, rate: string): Big =>
    amount.times(rate).times('0.01').round(currencyDecimals[input.currency], Big.roundHalfUp);
  const price = new Big(input.price);
  const discount = share(price, input.discountRate).plus(input.discount);
  // A form shows amounts although the discount is still too large.
  const net = discount.gt(price) ? new Big(0) : price.minus(discount);
  const tax = share(net, input.taxRate ?? '0');
  return { discount, tax, total: net.plus(tax) };
}
