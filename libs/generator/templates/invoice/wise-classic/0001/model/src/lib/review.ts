import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema, findDiscountProblems, findPrecisionProblems, type InvoiceInput } from './input';
import { presentAmounts, presentIssueDate, type PrintedAmounts } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  /** Empty without a valid date. */
  readonly issueDate: string;
}

/** Checks an unfinished invoice and calculates what it can, although a value is wrong. */
export function reviewInvoice(draft: InvoiceDraft): InvoiceReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  return {
    problems: [...problems, ...findPrecisionProblems(input), ...findReliableDiscountProblems(input, problems)],
    amounts: presentAmounts(input),
    issueDate: presentIssueDate(input),
  };
}

/** Without a wrong item the subtotal is too small to compare anything with it. */
function findReliableDiscountProblems(input: InvoiceInput, problems: readonly FieldProblem[]): FieldProblem[] {
  return problems.some(({ path }) => path[0] === 'items') ? [] : findDiscountProblems(input);
}
