import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs before an amount. Every amount ends with its code, so all dollars have the same one. */
const signs: Partial<Record<CurrencyCode, string>> = {
  AUD: '$',
  CAD: '$',
  EUR: '€',
  GBP: '£',
  HKD: '$',
  JPY: '¥',
  NZD: '$',
  SGD: '$',
  USD: '$',
};

/** The space in an amount, at which no line breaks. */
const noBreakSpace = '\u{A0}';

/** Prints an amount as the original does, such as `-$1 249,50 USD`. Its spaces do not break. */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  return print(amount, code, noBreakSpace);
}

/** Prints an amount without a space between the thousands, such as `$1249,50 USD`. */
export function formatPlainMoney(amount: Big, code: CurrencyCode): string {
  return print(amount, code, '');
}

function print(amount: Big, code: CurrencyCode, thousandsSeparator: string): string {
  const digits = formatFixed(amount.abs(), currencyDecimals[code]);
  const minus = amount.lt(0) && /[1-9]/.test(digits) ? '-' : '';
  return `${minus}${signs[code] ?? ''}${useComma(digits, thousandsSeparator)}${noBreakSpace}${code}`;
}

/** Turns `1,249.50` into `1 249,50`. */
export function useComma(digits: string, thousandsSeparator = noBreakSpace): string {
  return digits.replaceAll(/[,.]/g, (mark) => (mark === '.' ? ',' : thousandsSeparator));
}
