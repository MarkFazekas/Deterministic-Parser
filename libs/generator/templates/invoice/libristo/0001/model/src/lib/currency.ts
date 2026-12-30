import { currencyDecimals } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** Those of HUF and CZK are the original's; EUR has the usual one, and the others have their code. */
const signs: Partial<Record<CurrencyCode, string>> = { HUF: 'Ft', CZK: 'Kč', EUR: '€' };

/** Names a currency as the document prints it, such as `Ft`. */
export function findSign(code: CurrencyCode): string {
  return signs[code] ?? code;
}

/** Whether the total is rounded to a multiple of 5, as the original does in forints. */
export function isRoundedToFives(code: CurrencyCode): boolean {
  return code === 'HUF';
}

/** Prints an amount without its currency, such as `13 480,50`. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return useSpaceAndComma(formatFixed(amount, currencyDecimals[code]));
}

/** Prints an amount with its currency, such as `13 480,50 Ft`. */
export function formatWithSign(amount: Big, code: CurrencyCode): string {
  return `${formatAmount(amount, code)} ${findSign(code)}`;
}

/** Prints a quantity with all its decimals, such as `2,5`. */
export function formatQuantity(value: Big): string {
  return useSpaceAndComma(formatNumber(value));
}

function useSpaceAndComma(text: string): string {
  return text.replaceAll(',', ' ').replace('.', ',');
}
