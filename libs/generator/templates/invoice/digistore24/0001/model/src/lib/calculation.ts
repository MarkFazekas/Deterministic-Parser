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
  readonly discount: string;
  readonly discountRate: string;
  readonly taxRate: string;
}

/** The calculated amounts, all positive, also those of a credit note. */
export interface InvoiceAmounts<Item extends PricedItem = PricedItem> {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  /** The sum of the items, which the original does not print. */
  readonly subtotal: Big;
  readonly discount: Big;
  readonly net: Big;
  readonly tax: Big;
  readonly total: Big;
}

/**
 * Calculates an invoice; tax applies after the discount, which is an amount or a share of the items. Only `per-line`
 * rounds here. Otherwise the amounts are exact, because Big.js multiplies and adds without rounding.
 */
export function calculateAmounts<Item extends PricedItem>(input: CalculationInput<Item>): InvoiceAmounts<Item> {
  const decimals = currencyDecimals[input.currency];
  const round = (amount: Big): Big =>
    input.settings.rounding === 'per-line' ? amount.round(decimals, Big.roundHalfUp) : amount;
  // Big.js rounds divisions, so a percentage is a multiplication.
  const share = (amount: Big, percent: string): Big => round(amount.times(percent).times('0.01'));
  const items = input.items.map((item) => ({ ...item, amount: round(new Big(item.unitCost).times(item.quantity)) }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  // The input schema accepts only one of the two.
  const discount = share(subtotal, input.discountRate).plus(input.discount);
  const afterDiscount = subtotal.minus(discount);
  // A discount of the whole rounded subtotal can exceed the exact one by a fraction of a cent.
  const net = afterDiscount.lt(0) ? new Big(0) : afterDiscount;
  const tax = share(net, input.taxRate);
  return { items, subtotal, discount, net, tax, total: net.plus(tax) };
}
