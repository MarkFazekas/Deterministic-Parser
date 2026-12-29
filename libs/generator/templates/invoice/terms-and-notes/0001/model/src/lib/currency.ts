import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. That of USD is the original's; the others are the usual ones. A currency that is not here
 * has its code there, such as `CHF 64.00`.
 */
const signs: Partial<Record<CurrencyCode, string>> = {
  AUD: 'A$',
  CAD: 'CA$',
  EUR: '€',
  GBP: '£',
  HKD: 'HK$',
  JPY: '¥',
  NZD: 'NZ$',
  SGD: 'S$',
  USD: '$',
};

/** Prints an amount as the original does, such as `$64.00` or `-$12.80`. */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  const minus = amount.lt(0) ? '-' : '';
  const sign = signs[code] ?? `${code} `;
  return `${minus}${sign}${formatFixed(amount.abs(), decimals)}`;
}
