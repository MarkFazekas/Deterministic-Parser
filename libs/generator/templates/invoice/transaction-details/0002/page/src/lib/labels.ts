import { paymentLabels } from '@generator/invoice-transaction-details-page';
import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = { ...paymentLabels, helpLink: 'Underlined words about help' } as const satisfies FieldLabels;
