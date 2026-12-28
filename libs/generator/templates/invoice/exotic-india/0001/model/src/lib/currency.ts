import { currencyDecimals } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. Those of EUR and USD are the original's; the others are the usual ones. A currency that
 * is not here has its code there, such as `CHF 48`.
 */
const signs: Partial<Record<CurrencyCode, string>> = {
  AUD: 'A$',
  CAD: 'CA$',
  EUR: '€',
  GBP: '£',
  HKD: 'HK$',
  JPY: '¥',
  NZD: 'NZ$',
  SGD: 'S$',
  USD: '$',
};

/**
 * Prints an amount as the original does: a whole one without decimals, such as `$48`, others with all of them, never
 * with a separator of thousands, and euros with a decimal comma, such as `€1286,40`. An amount that only rounding makes
 * whole keeps its decimals, such as `$48.00` for 47.9999.
 */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  const decimals = countDecimals(amount.toFixed()) === 0 ? 0 : currencyDecimals[code];
  const digits = amount.toFixed(decimals, Big.roundHalfUp);
  const sign = signs[code] ?? `${code} `;
  return sign + (code === 'EUR' ? digits.replace('.', ',') : digits);
}
