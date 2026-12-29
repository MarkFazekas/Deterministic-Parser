import { currencyDecimals } from '@generator/shared';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/**
 * The signs before an amount. That of EUR is the original's; the others are the usual ones. A currency that is not here
 * has its code there, such as `CHF 64.00`.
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
 * Prints an amount as the original does: a point also between the thousands, a minus sign after that of the currency,
 * and no decimals for nothing, such as `€1.040.00`, `€-64.00` and `€0`.
 */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  const sign = signs[code] ?? `${code} `;
  const rounded = amount.round(currencyDecimals[code], Big.roundHalfUp);
  if (rounded.eq(0)) {
    return `${sign}0`;
  }
  const [integer = '', ...decimals] = rounded.abs().toFixed(currencyDecimals[code]).split('.');
  // eslint-disable-next-line sonarjs/super-linear-regex -- the input schema limits the number of digits
  const digits = [integer.replaceAll(/\B(?=(?:\d{3})+$)/g, '.'), ...decimals].join('.');
  return `${sign}${rounded.lt(0) ? '-' : ''}${digits}`;
}
