import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of an active ISO 4217 currency. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The codes that the template accepts. The original has no currency field and prints `$`. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs before an amount; every other currency prints its code. */
const symbols: Partial<Record<CurrencyCode, string>> = {
  AUD: 'AU$',
  CAD: 'CA$',
  CNY: '¥',
  EUR: '€',
  GBP: '£',
  INR: '₹',
  JPY: '¥',
  NZD: 'NZ$',
  SGD: 'SG$',
  USD: '$',
};

/** Prints an amount as in `$24.90` or, without a sign, `CHF 24.90`. */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  return `${symbols[code] ?? code.concat(' ')}${formatFixed(amount, decimals)}`;
}
