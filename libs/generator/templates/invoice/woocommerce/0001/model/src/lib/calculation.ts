import Big from 'big.js';

/** Adds up the prices, which are decimal strings. Each is that of a whole row, so the quantity does not count again. */
export function calculateTotal(items: readonly { readonly price: string }[]): Big {
  let total = new Big(0);
  for (const { price } of items) {
    total = total.plus(price);
  }
  return total;
}
