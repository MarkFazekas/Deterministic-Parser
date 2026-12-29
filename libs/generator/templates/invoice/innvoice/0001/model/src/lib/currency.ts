import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs behind an amount. That of HUF is the original's; EUR has the usual one, and the others have their code. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€' };

/** How many decimals an amount has. The original prints forints without the two that ISO 4217 gives them. */
export function countPrintedDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount without its currency, such as `12 500`. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return changeSeparators(formatFixed(amount, countPrintedDecimals(code)));
}

/** Prints an amount with its currency, such as `12 500 Ft`. */
export function formatWithSign(amount: Big, code: CurrencyCode): string {
  return `${formatAmount(amount, code)} ${signs[code] ?? code}`;
}

/** Prints a unit price with all its decimals, but at least two, such as `12 500,00`. */
export function formatUnitCost(value: string): string {
  const decimals = Math.max(countDecimals(value), 2);
  return changeSeparators(formatFixed(new Big(value), decimals));
}

/** Prints a quantity or a rate without trailing zeros, such as `1,5`. */
export function formatPlain(value: string): string {
  return changeSeparators(formatNumber(new Big(value)));
}

/** Puts a space between the thousands and a comma before the decimals. */
function changeSeparators(digits: string): string {
  return digits.replaceAll(',', ' ').replace('.', ',');
}
