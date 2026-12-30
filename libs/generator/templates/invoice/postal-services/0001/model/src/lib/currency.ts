import { currencyDecimals } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. The code is printed, never a sign. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** How many decimals an amount has. The original prints whole forints. */
export function countAmountDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount with a point between the thousands, such as `1.234.500` or `1.234,50`. */
export function formatAmount(value: Big, decimals: number): string {
  return swapSeparators(formatFixed(value, decimals));
}

/** Prints a number with all its digits, such as `1.234,5`. */
export function formatDigits(digits: string): string {
  return swapSeparators(formatNumber(new Big(digits)));
}

function swapSeparators(digits: string): string {
  return digits.replaceAll(/[,.]/g, (separator) => (separator === ',' ? '.' : ','));
}
