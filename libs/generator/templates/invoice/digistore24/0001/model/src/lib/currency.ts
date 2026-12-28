import { currencyDecimals } from '@generator/shared';
import { formatFixed } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of an active ISO 4217 currency. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The codes that the template accepts. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** Prints an amount after its code, as in `EUR -29.13`. An amount that rounds to zero has no sign. */
export function formatMoney(amount: Big, code: CurrencyCode, decimals: number = currencyDecimals[code]): string {
  const digits = formatFixed(amount.abs(), decimals);
  return `${code} ${amount.lt(0) && /[1-9]/.test(digits) ? '-' : ''}${digits}`;
}
