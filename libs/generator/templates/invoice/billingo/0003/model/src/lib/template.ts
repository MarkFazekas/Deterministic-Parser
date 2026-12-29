import type { Template } from '@generator/shared';
import { dejaVuSans } from '@generator/shared/dejavu-sans';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Billingo / 0003, the blue design of the invoice. */
export const billingo0003: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSans,
  present: presentInvoice,
};
