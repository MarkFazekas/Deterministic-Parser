import { currencyDecimals, type FieldProblem } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';

import { type CalculationInput, sumBeforeDiscount } from './calculation';
import type { CurrencyCode } from './currency';

/** Finds the amounts that have more decimals than their currency. */
export function findDecimalProblems(
  currency: CurrencyCode,
  amounts: readonly { readonly path: FieldProblem['path']; readonly amount: string }[],
): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return amounts.filter(({ amount }) => countDecimals(amount) > decimals).map(({ path }) => ({ path, message }));
}

/** Finds a discount that is larger than what it is taken from. */
export function findDiscountProblems(input: CalculationInput): FieldProblem[] {
  const sum = sumBeforeDiscount(input);
  return sum.lt(input.discount)
    ? [{ path: ['discount'], message: `Must not be larger than what it is taken from, which is ${sum.toFixed()}` }]
    : [];
}

/** The fields with an amount that must fit the currency. */
const amountFields = ['salesTax', 'shipping', 'handling', 'insurance', 'discount', 'fee'] as const;

/** Finds the problems that need more than one field, for the versions that mark words about help. */
export function findPaymentProblems(
  input: CalculationInput & { readonly helpNote: string; readonly helpLink: string },
): FieldProblem[] {
  const amounts = amountFields.map((field) => ({ path: [field], amount: input[field] }));
  return [
    ...findDecimalProblems(input.currency, amounts),
    ...findDiscountProblems(input),
    ...(input.helpNote.includes(input.helpLink)
      ? []
      : [{ path: ['helpLink'], message: 'Must be words of the text about help' }]),
  ];
}
