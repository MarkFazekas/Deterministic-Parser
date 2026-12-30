import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs of the currencies. That of HUF is the original's; EUR has the usual one, and the others have their code. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€' };

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

/** Finds what is printed for a currency. */
export function findSign(code: CurrencyCode): string {
  return signs[code] ?? code;
}

/** How many decimals the amount to pay is rounded to. The original pays whole forints, but prints them with decimals. */
export function countPaidDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount as the appendix does, without a space between the thousands, such as `12500,50`. */
export function formatAmount(value: Big, decimals: number): string {
  const digits = value.abs().toFixed(decimals, Big.roundHalfUp).replace('.', ',');
  return value.lt(0) ? `-${digits}` : digits;
}

/** Prints an amount as the first page does, such as `12 500,50`. */
export function formatGrouped(value: Big, decimals: number): string {
  return formatFixed(value, decimals).split(',').join(space).replace('.', ',');
}
