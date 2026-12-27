import Big from 'big.js';

import type { InvoiceInput } from './input';

/** An item with unit cost times quantity. */
export interface CalculatedItem {
  readonly description: string;
  readonly unitCost: Big;
  readonly quantity: Big;
  readonly amount: Big;
}

/** The exact amounts of an invoice; rounding is left to the printing. */
export interface InvoiceAmounts {
  readonly items: readonly CalculatedItem[];
  readonly subtotal: Big;
  readonly total: Big;
}

/** Calculates without rounding: Big.js multiplies and adds exactly. */
export function calculateAmounts(input: Pick<InvoiceInput, 'items'>): InvoiceAmounts {
  const items = input.items.map(({ description, unitCost, quantity }) => ({
    description,
    unitCost: new Big(unitCost),
    quantity: new Big(quantity),
    amount: new Big(unitCost).times(quantity),
  }));
  let subtotal = new Big(0);
  for (const { amount } of items) {
    subtotal = subtotal.plus(amount);
  }
  return { items, subtotal, total: subtotal };
}
