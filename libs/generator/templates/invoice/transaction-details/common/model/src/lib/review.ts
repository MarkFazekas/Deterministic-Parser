import type { FieldProblem } from '@generator/shared';

import { type AmountsInput, presentAmounts, type PrintedAmounts } from './amounts';
import { printTransactionDate } from './presentation';
import { findPaymentProblems } from './problems';

/** What a form shows beside an unfinished document. */
export interface PaymentReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  /** The date, the time and the time zone. */
  readonly transactionDate: string;
}

/** The fields that the discount is compared with. */
const discountedFields: ReadonlySet<unknown> = new Set(['items', 'salesTax', 'shipping', 'handling', 'insurance']);

/** Checks an unfinished document, of which every wrong value was left out, and calculates what it can. */
export function reviewPayment({
  problems,
  input,
}: {
  readonly problems: readonly FieldProblem[];
  readonly input: AmountsInput & Parameters<typeof findPaymentProblems>[0] & Parameters<typeof printTransactionDate>[0];
}): PaymentReview {
  const isSumUnknown = problems.some(({ path }) => discountedFields.has(path[0]));
  return {
    problems: [...problems, ...findPaymentProblems(isSumUnknown ? { ...input, discount: '0' } : input)],
    amounts: presentAmounts(input),
    transactionDate: printTransactionDate(input),
  };
}
