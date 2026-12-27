import { type CurrencyCode, getCurrency } from '@generator/shared';
import Big from 'big.js';

import type { Rounding } from './settings';

/** What the calculation needs from an input document; every number is a decimal string. */
export interface CalculationInput {
  readonly currency: CurrencyCode;
  readonly settings: { readonly rounding: Rounding };
  readonly items: readonly { readonly description: string; readonly unitCost: string; readonly quantity: string }[];
  readonly discount: string;
  readonly taxRate: string;
  readonly shipping: string;
}

/** An item with unit cost times quantity. */
export interface CalculatedItem {
  readonly description: string;
  readonly unitCost: Big;
  readonly quantity: Big;
  readonly amount: Big;
}

/** The amounts of an invoice. */
export interface InvoiceAmounts {
  readonly items: readonly CalculatedItem[];
  readonly subtotal: Big;
  readonly discount: Big;
  /** In percent. */
  readonly taxRate: Big;
  readonly tax: Big;
  readonly shipping: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice: tax applies after the discount, and shipping is not taxed. Only `per-line` rounds here, each
 * line and the tax; otherwise the amounts are exact, because Big.js multiplies and adds without rounding.
 */
export function calculateAmounts(input: CalculationInput): InvoiceAmounts {
  const round = getRounding(input);
  const items = input.items.map(({ description, unitCost, quantity }) => ({
    description,
    unitCost: new Big(unitCost),
    quantity: new Big(quantity),
    amount: round(new Big(unitCost).times(quantity)),
  }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  const discount = new Big(input.discount);
  const taxRate = new Big(input.taxRate);
  const shipping = new Big(input.shipping);
  const afterDiscount = subtotal.minus(discount);
  // A discount of the whole printed subtotal can exceed the exact one by a fraction of a cent.
  const taxable = afterDiscount.lt(0) ? new Big(0) : afterDiscount;
  // Big.js rounds divisions, so the percentage is a multiplication.
  const tax = round(taxable.times(taxRate).times('0.01'));
  return { items, subtotal, discount, taxRate, tax, shipping, total: taxable.plus(tax).plus(shipping) };
}

function getRounding({ currency, settings }: CalculationInput): (amount: Big) => Big {
  const { decimals } = getCurrency(currency);
  return (amount) => (settings.rounding === 'per-line' ? amount.round(decimals, Big.roundHalfUp) : amount);
}
