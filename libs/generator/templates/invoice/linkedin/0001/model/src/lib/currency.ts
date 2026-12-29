import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * Prints an amount as the original does, with the code right before the number, such as `EUR64.00` or `-EUR12.80`. No
 * original shows a sign, so every currency has its code.
 */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  return `${amount.lt(0) ? '-' : ''}${code}${formatFixed(amount.abs(), decimals)}`;
}
