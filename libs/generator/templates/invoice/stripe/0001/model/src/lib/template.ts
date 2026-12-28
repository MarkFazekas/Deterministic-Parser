import type { Template } from '@generator/shared';
import { inter } from '@generator/shared/inter';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Stripe / 0001, the design that Stripe gives the invoices of every seller. */
export const stripe0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: inter,
  present: presentInvoice,
};
