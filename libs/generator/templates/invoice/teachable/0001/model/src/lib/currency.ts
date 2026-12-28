import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. That of USD is the original's; the others are the usual ones. A currency that is not here
 * has its code there, such as `CHF 35`.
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

/** Prints an amount as the original does: a whole one without decimals, such as `$45`, and others as `-$22.50`. */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  const decimals = countDecimals(amount.toFixed()) === 0 ? 0 : currencyDecimals[code];
  const minus = amount.lt(0) ? '-' : '';
  const sign = signs[code] ?? `${code} `;
  return `${minus}${sign}${formatFixed(amount.abs(), decimals)}`;
}
