import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** How many decimals a total has. The original prints forints without the two that they have in the items. */
export function countTotalDecimals(code: CurrencyCode): number {
  return code === 'HUF' ? 0 : currencyDecimals[code];
}

/** Prints an amount of an item, such as `1,250.40`. */
export function formatItemAmount(amount: Big, code: CurrencyCode): string {
  return formatFixed(amount, currencyDecimals[code]);
}

/** Prints an amount of the summary, such as `1,250`. */
export function formatTotal(amount: Big, code: CurrencyCode): string {
  return formatFixed(amount, countTotalDecimals(code));
}

/** Prints a unit price with all its decimals, but at least those of the currency. */
export function formatUnitCost(value: string, code: CurrencyCode): string {
  return formatFixed(new Big(value), Math.max(countDecimals(value), currencyDecimals[code]));
}
