import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

import type { CurrencyCode } from './currency';

/** What the calculation needs from an input document; every number is a decimal string without a sign. */
export interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly items: readonly { readonly unitCost: string; readonly quantity: string }[];
  /** What was paid, if there are no items and the version has such payments. */
  readonly amount?: string;
  readonly salesTax: string;
  readonly shipping: string;
  readonly handling: string;
  readonly insurance: string;
  readonly discount: string;
  readonly fee: string;
}

/** The calculated amounts of a payment, all without the minus of money that was paid. */
interface PaymentAmounts {
  /** Unit price times quantity of each item. */
  readonly items: readonly Big[];
  readonly purchaseTotal: Big;
  readonly gross: Big;
  readonly net: Big;
}

/** Calculates a payment. Each item is rounded to the currency, half away from zero, and then added. */
export function calculateAmounts(input: CalculationInput): PaymentAmounts {
  const decimals = currencyDecimals[input.currency];
  const items = input.items.map(({ unitCost, quantity }) =>
    new Big(unitCost).times(quantity).round(decimals, Big.roundHalfUp),
  );
  const purchaseTotal = sum(items);
  const paidFor = items.length > 0 ? purchaseTotal : new Big(input.amount ?? 0);
  const extras = sum([input.salesTax, input.shipping, input.handling, input.insurance]);
  const difference = paidFor.plus(extras).minus(input.discount);
  // A form shows amounts although the discount is still too large.
  const gross = difference.lt(0) ? new Big(0) : difference;
  return { items, purchaseTotal, gross, net: gross.plus(input.fee) };
}

/** What the discount is taken from. */
export function sumBeforeDiscount(input: CalculationInput): Big {
  return calculateAmounts({ ...input, discount: '0' }).gross;
}

function sum(amounts: readonly (Big | string)[]): Big {
  let total = new Big(0);
  for (const amount of amounts) {
    total = total.plus(amount);
  }
  return total;
}
