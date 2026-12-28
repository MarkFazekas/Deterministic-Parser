import { currencyDecimals } from '@generator/shared';

/** The code of an active ISO 4217 currency. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The codes that the template accepts. The originals are all in euro. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The signs after an amount; every other currency prints its code, because a sign such as `$` has several. */
const symbols: Partial<Record<CurrencyCode, string>> = { EUR: '€', GBP: '£', USD: '$' };

/** What stands after an amount. */
export function currencySign(code: CurrencyCode): string {
  return symbols[code] ?? code;
}
