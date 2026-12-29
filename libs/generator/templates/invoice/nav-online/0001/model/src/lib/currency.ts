import { currencyDecimals } from '@generator/shared';
import { countDecimals, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

const noBreakSpace = '\u{A0}';

/** Prints an amount of the table as the original does, such as `61 350,00`, without its currency. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return useSpaces(formatFixed(amount, currencyDecimals[code]));
}

/** Prints an amount with its currency, such as `61 350,00 HUF`. */
export function formatMoney(amount: Big, code: CurrencyCode): string {
  return `${formatAmount(amount, code)} ${code}`;
}

/** Prints a quantity or a unit price: with all its decimals, but at least as many as given, such as `2,00`. */
export function formatDecimal(value: string, minimumDecimals: number): string {
  const decimals = Math.max(countDecimals(value), minimumDecimals);
  return useSpaces(formatFixed(new Big(value), decimals));
}

/** Prints a rate with the decimals that it needs, such as `20%`. */
export function formatRate(rate: string): string {
  return `${useSpaces(formatNumber(new Big(rate)))}%`;
}

/** Puts a space that breaks no line between the thousands, and a comma before the decimals. */
function useSpaces(digits: string): string {
  return digits.split(',').join(noBreakSpace).replace('.', ',');
}
