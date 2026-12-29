import { currencyDecimals } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import type Big from 'big.js';

import type { Settings } from './settings';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs behind the total. That of HUF is the original's; the others are the usual ones. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€', GBP: '£', JPY: '¥', USD: '$' };

/** How many decimals an amount has. The original prints forints without the two that ISO 4217 gives them. */
export function countPrintedDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount of the table as the original does, such as `12 500`, without its currency. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return useSpaces(formatFixed(amount, countPrintedDecimals(code)));
}

/** Prints a number with all its decimals, such as `5 118,1102`. */
export function formatDecimal(value: Big): string {
  return useSpaces(formatNumber(value));
}

/** Prints the total with its currency, such as `12 500 Ft`. */
export function formatTotal(amount: Big, code: CurrencyCode, currencySign: Settings['currencySign']): string {
  const sign = currencySign === 'symbol' ? (signs[code] ?? code) : code;
  return `${formatAmount(amount, code)} ${sign}`;
}

/** Puts a space between the thousands and a comma before the decimals. */
function useSpaces(digits: string): string {
  return digits.replaceAll(',', ' ').replace('.', ',');
}
