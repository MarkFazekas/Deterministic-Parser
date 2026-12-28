import type { FieldProblem, TemplateId } from '@generator/shared';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { findIndependentProblems, findSubtotalProblems, type InvoiceInput, makeFieldsSchema } from './input';
import { presentAmounts, presentDates, type PrintedAmounts, type PrintedDates } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<ReturnType<typeof makeFieldsSchema>>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  readonly dates: PrintedDates;
}

/** Makes the check of unfinished invoices of one version. It calculates what it can, although a value is wrong. */
export function makeReview(templateId: TemplateId): (draft: InvoiceDraft) => InvoiceReview {
  const fieldsSchema = makeFieldsSchema(templateId);
  return (draft) => {
    const { problems, input } = readDraft(fieldsSchema, draft);
    return {
      problems: [...problems, ...findIndependentProblems(input), ...findReliableSubtotalProblems(input, problems)],
      amounts: presentAmounts(input),
      dates: presentDates(input),
    };
  };
}

/** Without a wrong item the subtotal is another one, so nothing can be compared with it. */
function findReliableSubtotalProblems(input: InvoiceInput, problems: readonly FieldProblem[]): FieldProblem[] {
  return problems.some(({ path }) => path[0] === 'items') ? [] : findSubtotalProblems(input);
}
