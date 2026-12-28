import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of an active ISO 4217 currency. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The codes that the template accepts. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. The original has only the dollar; the others are the usual ones. A currency that is not
 * here has its code there, such as `CHF 35.00`.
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

/** Prints an amount after its sign, as in `-$12.50`. An amount that rounds to zero has no minus. */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  const digits = formatFixed(amount.abs(), decimals);
  const minus = amount.lt(0) && /[1-9]/.test(digits) ? '-' : '';
  const sign = signs[code] ?? `${code} `;
  return `${minus}${sign}${digits}`;
}
