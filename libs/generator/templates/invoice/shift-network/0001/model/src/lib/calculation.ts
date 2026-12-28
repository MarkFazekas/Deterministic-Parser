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
  readonly payments: readonly { readonly amount: string }[];
}

/** The calculated amounts of an invoice. */
export interface InvoiceAmounts<Item extends PricedItem = PricedItem> {
  /** The items as in the input, each with unit cost times quantity. */
  readonly items: readonly (Item & { readonly amount: Big })[];
  /** The sum of the items as it is printed. */
  readonly purchases: Big;
  readonly paid: Big;
  /** What is still to be paid; negative after a payment of too much. */
  readonly outstanding: Big;
}

/** Calculates an invoice. Big.js multiplies and adds without rounding. */
export function calculateAmounts<Item extends PricedItem>(input: CalculationInput<Item>): InvoiceAmounts<Item> {
  const round = (amount: Big): Big => amount.round(currencyDecimals[input.currency], Big.roundHalfUp);
  const items = input.items.map((item) => {
    const amount = new Big(item.unitCost).times(item.quantity);
    return { ...item, amount: input.settings.rounding === 'per-line' ? round(amount) : amount };
  });
  const purchases = round(sum(items.map(({ amount }) => amount)));
  const paid = sum(input.payments.map(({ amount }) => new Big(amount)));
  return { items, purchases, paid, outstanding: purchases.minus(paid) };
}

function sum(amounts: readonly Big[]): Big {
  let total = new Big(0);
  for (const amount of amounts) {
    total = total.plus(amount);
  }
  return total;
}
