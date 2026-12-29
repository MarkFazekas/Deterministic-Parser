import { findVatProblems, type InvoiceReview, presentDates } from '@generator/invoice-billingo-model';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema } from './input';
import { calculateInvoice } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<typeof fieldsSchema>;

/** Checks an unfinished invoice and calculates what it can, although a value is wrong. */
export function reviewInvoice(draft: InvoiceDraft): InvoiceReview {
  const { problems, input } = readDraft(fieldsSchema, draft);
  return {
    problems: [...problems, ...findVatProblems(input.items)],
    amounts: calculateInvoice(input),
    dates: presentDates(input),
  };
}
