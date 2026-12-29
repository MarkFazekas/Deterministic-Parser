import { type PaymentReview, reviewPayment } from '@generator/invoice-transaction-details-model';
import { readDraft } from '@generator/shared/model';
import type * as z from 'zod';

import { fieldsSchema } from './input';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type TransactionDraft = z.input<typeof fieldsSchema>;

/** Checks an unfinished document and calculates what it can, although a value is wrong. */
export function reviewTransaction(draft: TransactionDraft): PaymentReview {
  return reviewPayment(readDraft(fieldsSchema, draft));
}
