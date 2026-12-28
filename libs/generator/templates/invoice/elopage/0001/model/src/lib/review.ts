import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { findDependencyProblems, findDiscountProblems } from './checks';
import { fieldsSchema, type InvoiceInput } from './fields';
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
  const wrongFields = new Set(problems.map(({ path }) => path[0]));
  return {
    problems: [
      ...problems,
      // A wrong value counts as left out here, which its own problem already explains.
      ...findDependencyProblems(input).filter(({ path }) => !wrongFields.has(path[0])),
      ...findReliableDiscountProblems(input, problems),
    ],
    amounts: presentAmounts(input),
    dates: presentDates(input),
  };
}

/** Without a wrong value the price of an item is too small to compare anything with it. */
function findReliableDiscountProblems(input: InvoiceInput, problems: readonly FieldProblem[]): FieldProblem[] {
  const wrongItems = new Set(problems.filter(({ path }) => path[0] === 'items').map(({ path }) => path[1]));
  return findDiscountProblems(input).filter(({ path }) => !wrongItems.has(path[1]));
}
