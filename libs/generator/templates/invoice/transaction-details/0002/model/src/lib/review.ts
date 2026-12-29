import { printTransactionDate } from '@generator/invoice-transaction-details-model';
import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema, findProblems } from './input';
import { presentAmounts, type PrintedAmounts } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type TransactionDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished document. */
export interface TransactionReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  /** The date, the time and the time zone. */
  readonly transactionDate: string;
}

/** The fields that the discount is compared with. */
const discountedFields: ReadonlySet<unknown> = new Set(['items', 'salesTax', 'shipping', 'handling', 'insurance']);

/** Checks an unfinished document and calculates what it can, although a value is wrong. */
export function reviewTransaction(draft: TransactionDraft): TransactionReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  const isSumUnknown = problems.some(({ path }) => discountedFields.has(path[0]));
  return {
    problems: [...problems, ...findProblems(isSumUnknown ? { ...input, discount: '0' } : input)],
    amounts: presentAmounts(input),
    transactionDate: printTransactionDate(input),
  };
}
