import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema, findProblems } from './input';
import { presentAmounts, presentDate, type PrintedAmounts } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type ReceiptDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished receipt. */
export interface ReceiptReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  /** Empty without a date. */
  readonly purchaseDate: string;
}

/** Checks an unfinished receipt and calculates what it can, although a value is wrong. */
export function reviewReceipt(draft: ReceiptDraft): ReceiptReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  // Without a wrong price, the discount cannot be compared with it.
  const isPriceWrong = problems.some(({ path }) => path[0] === 'price');
  return {
    problems: [...problems, ...findProblems(isPriceWrong ? { ...input, discount: '0' } : input)],
    amounts: presentAmounts(input),
    purchaseDate: presentDate(input),
  };
}
