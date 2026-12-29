import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema, findDecimalProblems, findDiscountProblems } from './input';
import { presentAmounts, presentDates, type PrintedAmounts, type PrintedDates } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  readonly dates: PrintedDates;
}

/** Checks an unfinished invoice and calculates what it can, although a value is wrong. */
export function reviewInvoice(draft: InvoiceDraft): InvoiceReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  // With a wrong item, the discount cannot be compared with their sum.
  const isItemWrong = problems.some(({ path }) => path[0] === 'items');
  return {
    problems: [...problems, ...findDecimalProblems(input), ...(isItemWrong ? [] : findDiscountProblems(input))],
    amounts: presentAmounts(input),
    dates: presentDates(input),
  };
}
