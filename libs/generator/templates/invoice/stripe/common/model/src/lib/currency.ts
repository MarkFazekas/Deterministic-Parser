import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. Those of USD, EUR and SGD are the original's; the others are the usual ones. A currency
 * that is not here has its code there, such as `CHF 35.00`.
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

/** Prints an amount with its currency, such as `-$3.60`, and forints as the original does, such as `12,500.00Ft`. */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  const digits = formatFixed(amount.abs(), decimals);
  // What rounds to zero has no sign.
  const minus = amount.lt(0) && /[1-9]/.test(digits) ? '-' : '';
  const sign = signs[code] ?? `${code} `;
  return code === 'HUF' ? `${minus}${digits}Ft` : `${minus}${sign}${digits}`;
}

/** Prints the amount due, which has `USD` after a dollar sign, such as `$35.00 USD`. */
export function formatAmountDue(amount: Big, code: CurrencyCode): string {
  return code === 'USD' ? `${formatMoney(amount, code)} USD` : formatMoney(amount, code);
}
