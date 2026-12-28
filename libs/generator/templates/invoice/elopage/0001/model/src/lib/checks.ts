import { currencyDecimals, type FieldProblem } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import type { InvoiceInput } from './fields';

/** A rule about more than one field, and whether it is broken. */
interface Check extends FieldProblem {
  readonly isWrong: boolean;
}

/** Finds the fields that would not be printed, or would contradict another one. */
export function findDependencyProblems(input: InvoiceInput): FieldProblem[] {
  return [...findCancellationProblems(input), ...findReverseChargeProblems(input)];
}

function findCancellationProblems(input: InvoiceInput): FieldProblem[] {
  const { kind, cancelledInvoiceNumber, cancelledInvoiceDate } = input;
  return selectProblems([
    {
      path: ['cancelledInvoiceNumber'],
      isWrong: isFilled(cancelledInvoiceNumber) && kind === 'invoice',
      message: 'Is only printed on a cancellation',
    },
    {
      path: ['cancelledInvoiceDate'],
      isWrong: cancelledInvoiceDate !== undefined && !isFilled(cancelledInvoiceNumber),
      message: 'Is only printed with the number of the cancelled invoice',
    },
  ]);
}

function findReverseChargeProblems(input: InvoiceInput): FieldProblem[] {
  const { taxRate, reverseChargeCountry, reverseChargeRate, reverseChargeAmount, reverseChargeNote } = input;
  const hasReverseCharge = isFilled(reverseChargeCountry);
  const needsCountry = 'Is only printed with the country of the reverse charge';
  return selectProblems([
    {
      path: ['taxRate'],
      isWrong: hasReverseCharge && !new Big(taxRate).eq(0),
      message: 'Must be 0 with a reverse charge, because the customer pays the VAT',
    },
    {
      path: ['reverseChargeRate'],
      isWrong: hasReverseCharge && reverseChargeRate === undefined,
      message: 'Is required with the country of the reverse charge',
    },
    {
      path: ['reverseChargeRate'],
      isWrong: !hasReverseCharge && reverseChargeRate !== undefined,
      message: needsCountry,
    },
    {
      path: ['reverseChargeAmount'],
      isWrong: !hasReverseCharge && reverseChargeAmount !== undefined,
      message: needsCountry,
    },
    { path: ['reverseChargeNote'], isWrong: !hasReverseCharge && isFilled(reverseChargeNote), message: needsCountry },
    {
      path: ['reverseChargeAmount'],
      isWrong: hasTooManyDecimals(input, reverseChargeAmount),
      message: describeDecimals(input),
    },
  ]);
}

/** Compares each discount with the price of its item as it is printed. */
export function findDiscountProblems(input: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[input.currency];
  return calculateAmounts(input).items.flatMap(({ item: { discount, discountCode }, price }, index) =>
    selectProblems([
      {
        path: ['items', index, 'discount'],
        isWrong: hasTooManyDecimals(input, discount),
        message: describeDecimals(input),
      },
      {
        path: ['items', index, 'discount'],
        isWrong: price.net.lt(discount),
        message: `Must not be larger than the price of the item, which is ${price.net.toFixed(decimals)}`,
      },
      {
        path: ['items', index, 'discountCode'],
        isWrong: isFilled(discountCode) && new Big(discount).eq(0),
        message: 'Is only printed with a discount',
      },
    ]),
  );
}

/** Whether a text has more than spaces. */
export function isFilled(text: string): boolean {
  return text.trim() !== '';
}

function hasTooManyDecimals({ currency }: InvoiceInput, amount = '0'): boolean {
  return countDecimals(amount) > currencyDecimals[currency];
}

function describeDecimals({ currency }: InvoiceInput): string {
  return `Must not have more than ${String(currencyDecimals[currency])} decimals, like every amount in ${currency}`;
}

function selectProblems(checks: readonly Check[]): FieldProblem[] {
  return checks.filter(({ isWrong }) => isWrong).map(({ path, message }) => ({ path, message }));
}
