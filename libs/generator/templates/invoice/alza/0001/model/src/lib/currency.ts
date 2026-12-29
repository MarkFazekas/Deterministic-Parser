import { currencyDecimals } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import type Big from 'big.js';

/** The code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from: every active one. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The step to which the amount to pay is rounded: whole tens of forints, as in the original. */
export function findRoundingStep(code: CurrencyCode): string | undefined {
  return code === 'HUF' ? '10' : undefined;
}

/** Prints an amount as the original does, such as `12 500,00`, without its currency. */
export function formatAmount(amount: Big, code: CurrencyCode): string {
  return formatFixed(amount, currencyDecimals[code]).replaceAll(',', ' ').replace('.', ',');
}

/** Prints an amount without a space between the thousands, as the original does for the offers. */
export function formatPlainAmount(amount: Big, code: CurrencyCode): string {
  return formatAmount(amount, code).replaceAll(' ', '');
}

/** Prints a number with all its decimals, such as `2,5`. */
export function formatDecimal(value: Big): string {
  return formatNumber(value).replaceAll(',', ' ').replace('.', ',');
}
