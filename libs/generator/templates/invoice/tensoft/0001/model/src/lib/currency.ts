import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs behind an amount. That of HUF is the original's; EUR has the usual one, and the others have their code. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€' };

/** Prints an amount without its currency, such as `12,500.00`. The original prints forints with two decimals too. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return formatFixed(amount, currencyDecimals[code]);
}

/** Prints an amount with its currency, such as `12,500.00 Ft`. */
export function formatWithSign(amount: Big, code: CurrencyCode): string {
  return `${formatAmount(amount, code)} ${signs[code] ?? code}`;
}

/** Prints a quantity or a unit price with all its decimals, but at least two, such as `12,500.00`. */
export function formatDecimal(value: string): string {
  return formatFixed(new Big(value), Math.max(countDecimals(value), 2));
}
