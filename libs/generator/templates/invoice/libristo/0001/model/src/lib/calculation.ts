import Big from 'big.js';

/** The amounts and numbers of the input, as decimal strings. */
export interface PricedOrder {
  readonly items: readonly { readonly price: string; readonly quantity: string }[];
  readonly shipping?: string | undefined;
  readonly discount?: string | undefined;
}

/** How the amounts are rounded and converted. */
export interface Conversion {
  /** Decimals of the currency of the document. */
  readonly decimals: number;
  /** Whether the total becomes a multiple of 5. */
  readonly toFives: boolean;
  /** How much of the currency of the VAT summary one unit of the currency is worth. */
  readonly rate: string;
  /** Decimals of the currency of the VAT summary. */
  readonly vatDecimals: number;
}

/** The calculated amounts. */
interface OrderAmounts {
  /** The price of each item. */
  readonly items: readonly Big[];
  readonly shipping: Big | undefined;
  /** Below zero. */
  readonly discount: Big | undefined;
  /** What the total was changed by to become a multiple of 5; nothing if it was one, or need not be. */
  readonly rounding: Big | undefined;
  readonly total: Big;
  /** The total in the currency of the VAT summary. */
  readonly vatTotal: Big;
  /** How many pieces the items are. */
  readonly pieces: Big;
}

const zero = new Big(0);

/** Calculates a document. As in the original, the VAT summary adds up rows that are each converted and rounded. */
export function calculateAmounts(order: PricedOrder, conversion: Conversion): OrderAmounts {
  const { decimals, toFives, rate, vatDecimals } = conversion;
  const items = order.items.map(({ price }) => round(price, decimals));
  const shipping = order.shipping === undefined ? undefined : round(order.shipping, decimals);
  const discount = order.discount === undefined ? undefined : zero.minus(round(order.discount, decimals));
  const rows = [...items, shipping ?? zero, discount ?? zero];
  const total = toFives ? roundToFives(sum(rows)) : sum(rows);
  const rounding = total.minus(sum(rows));
  return {
    items,
    shipping,
    discount,
    rounding: rounding.eq(0) ? undefined : rounding,
    total,
    vatTotal: sum([...rows, rounding].map((row) => row.times(rate).round(vatDecimals, Big.roundHalfUp))),
    pieces: sum(order.items.map(({ quantity }) => new Big(quantity))),
  };
}

function round(amount: string, decimals: number): Big {
  return new Big(amount).round(decimals, Big.roundHalfUp);
}

function roundToFives(amount: Big): Big {
  // Big.js rounds divisions, so a fifth is a multiplication.
  return amount.times('0.2').round(0, Big.roundHalfUp).times(5);
}

function sum(amounts: readonly Big[]): Big {
  let total = zero;
  for (const amount of amounts) {
    total = total.plus(amount);
  }
  return total;
}
