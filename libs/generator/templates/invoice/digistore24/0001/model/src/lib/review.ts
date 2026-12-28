import type { FieldProblem } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema, findDiscountProblems, findFieldProblems, type InvoiceInput } from './input';
import {
  type KindLabels,
  labels,
  presentAmounts,
  presentDates,
  type PrintedAmounts,
  type PrintedDates,
} from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  readonly dates: PrintedDates;
  readonly labels: KindLabels;
}

/** Checks an unfinished invoice and calculates what it can, although a value is wrong. */
export function reviewInvoice(draft: InvoiceDraft): InvoiceReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  return {
    problems: [...problems, ...findFieldProblems(input), ...findReliableDiscountProblems(input, problems)],
    amounts: presentAmounts(input),
    dates: presentDates(input),
    labels: labels[input.settings.invoiceKind],
  };
}

/** Without a wrong item the sum is too small to compare anything with it. */
function findReliableDiscountProblems(input: InvoiceInput, problems: readonly FieldProblem[]): FieldProblem[] {
  return problems.some(({ path }) => path[0] === 'items') ? [] : findDiscountProblems(input);
}
