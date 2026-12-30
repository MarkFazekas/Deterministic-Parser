import { currencyDecimals } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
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

/** How many decimals the total has. The original rounds forints to whole ones, although its items have two decimals. */
export function countTotalDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints a number as the original does, without zeros at the end of its decimals, such as `12 500,5`. */
export function formatDecimal(value: Big): string {
  return formatNumber(value).split(',').join(space).replace('.', ',');
}

/** Prints an amount rounded half away from zero, and what rounds to nothing as `0`, without a sign. */
export function formatRounded(value: Big, decimals: number): string {
  const rounded = value.round(decimals, Big.roundHalfUp);
  return rounded.eq(0) ? '0' : formatDecimal(rounded);
}
