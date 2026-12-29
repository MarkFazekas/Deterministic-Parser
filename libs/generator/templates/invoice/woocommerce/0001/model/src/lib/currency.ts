import { currencyDecimals } from '@generator/shared';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs after an amount. That of HUF is the original's; the others are the usual ones. A currency that is not here
 * has its code there, such as `73.00 CHF`.
 */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', EUR: '€', GBP: '£', JPY: '¥', USD: '$' };

/** How many decimals an amount has. The original prints forints without the two that ISO 4217 gives them. */
export function countPrintedDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount as the original does, such as `12500 Ft`: without a separator between the thousands. */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  return `${amount.toFixed(countPrintedDecimals(code))} ${signs[code] ?? code}`;
}
