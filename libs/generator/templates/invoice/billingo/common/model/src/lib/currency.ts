import { currencyDecimals } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs behind every amount. That of HUF is the original's; the others are the usual ones. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€', GBP: '£', JPY: '¥', USD: '$' };

/** How many decimals ISO 4217 gives a currency, two for forints. */
export function countItemDecimals(code: CurrencyCode): number {
  return currencyDecimals[code];
}

/** How many decimals a total has, and an item at least. The original prints whole forints without any. */
export function countPrintedDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount of an item with all its decimals, such as `735 Ft`, `735,25 Ft` or `735,50 €`. */
export function formatItemAmount(amount: Big, code: CurrencyCode): string {
  const decimals = countPrintedDecimals(code);
  const isShort = amount.eq(amount.round(decimals, Big.roundDown));
  return addSign(isShort ? formatFixed(amount, decimals) : formatNumber(amount), code);
}

/** Prints a total, such as `47 350 Ft`. */
export function formatTotal(amount: Big, code: CurrencyCode): string {
  // Without this, an amount just below zero would be printed as -0.
  const rounded = amount.round(countPrintedDecimals(code), Big.roundHalfUp).plus(0);
  return addSign(formatFixed(rounded, countPrintedDecimals(code)), code);
}

/** Prints a number with all its decimals, such as `1,5`. */
export function formatDecimal(value: Big): string {
  return useSpaces(formatNumber(value));
}

function addSign(digits: string, code: CurrencyCode): string {
  return `${useSpaces(digits)} ${signs[code] ?? code}`;
}

/** Puts a space between the thousands and a comma before the decimals. */
function useSpaces(digits: string): string {
  return digits.replaceAll(',', ' ').replace('.', ',');
}
