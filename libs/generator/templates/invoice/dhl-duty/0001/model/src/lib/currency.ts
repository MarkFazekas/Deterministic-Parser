import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** Prints an amount without its currency, such as `4,350.00`. Forints have two decimals too, as in the original. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return formatFixed(amount, currencyDecimals[code]);
}

/** Prints a unit price or a rate with all its decimals, but at least as many as given, such as `20.00`. */
export function formatWithDecimals(value: string, atLeast: number): string {
  return formatFixed(new Big(value), Math.max(countDecimals(value), atLeast));
}
